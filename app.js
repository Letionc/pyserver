// 获取DOM元素
const fileDropArea = document.getElementById('file-drop-area');
const fileInput = document.getElementById('file-input');
const browseBtn = document.getElementById('browse-btn');
const fileList = document.getElementById('file-list');
const selectedFiles = document.getElementById('selected-files');
const uploadBtn = document.getElementById('upload-btn');
const progressContainer = document.getElementById('progress-container');
const overallProgress = document.getElementById('overall-progress');
const overallPercentage = document.getElementById('overall-percentage');
const currentProgress = document.getElementById('current-progress');
const currentPercentage = document.getElementById('current-percentage');
const currentFileName = document.getElementById('current-file-name');
const resultContainer = document.getElementById('result-container');

// 存储选中的文件
let files = [];

// 浏览文件按钮点击事件
browseBtn.addEventListener('click', () => {
    fileInput.click();
});

// 文件选择事件
fileInput.addEventListener('change', (e) => {
    handleFiles(e.target.files);
});

// 拖放事件处理
fileDropArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    fileDropArea.classList.add('file-drop-active');
});

fileDropArea.addEventListener('dragleave', () => {
    fileDropArea.classList.remove('file-drop-active');
});

fileDropArea.addEventListener('drop', (e) => {
    e.preventDefault();
    fileDropArea.classList.remove('file-drop-active');
    handleFiles(e.dataTransfer.files);
});

// 处理选中的文件
function handleFiles(selectedFiles) {
    if (selectedFiles.length === 0) return;
    
    // 清空现有列表并添加新文件
    files = Array.from(selectedFiles);
    updateFileList();
    
    // 显示文件列表并启用上传按钮
    fileList.classList.remove('hidden');
    uploadBtn.disabled = false;
}

// 更新文件列表显示
function updateFileList() {
    selectedFiles.innerHTML = '';
    
    files.forEach((file, index) => {
        const fileSize = formatFileSize(file.size);
        const fileExtension = getFileExtension(file.name);
        
        const li = document.createElement('li');
        li.className = 'flex items-center justify-between p-2 bg-gray-50 rounded-md';
        li.innerHTML = `
            <div class="flex items-center">
                <i class="fa fa-file-${fileExtension || 'o'} text-primary mr-3"></i>
                <div>
                    <div class="font-medium text-gray-800 truncate max-w-xs md:max-w-md">${file.name}</div>
                    <div class="text-sm text-gray-500">${fileSize}</div>
                </div>
            </div>
            <button class="remove-file text-gray-400 hover:text-danger transition-colors" data-index="${index}">
                <i class="fa fa-times"></i>
            </button>
        `;
        
        selectedFiles.appendChild(li);
    });
    
    // 添加删除文件事件
    document.querySelectorAll('.remove-file').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const index = parseInt(e.currentTarget.dataset.index);
            files.splice(index, 1);
            
            if (files.length === 0) {
                fileList.classList.add('hidden');
                uploadBtn.disabled = true;
            } else {
                updateFileList();
            }
        });
    });
}

// 上传按钮点击事件
uploadBtn.addEventListener('click', startUpload);

// 开始上传文件
function startUpload() {
    if (files.length === 0) return;
    
    // 重置进度显示
    resetProgress();
    
    // 显示进度容器
    progressContainer.classList.remove('hidden');
    resultContainer.classList.add('hidden');
    
    // 开始逐个上传文件
    uploadFilesSequentially(0);
}

// 辅助函数：将 ArrayBuffer 转换为 Base64
function arrayBufferToBase64(buffer) {
    let binary = '';
    const bytes = new Uint8Array(buffer);
    const len = bytes.byteLength;
    for (let i = 0; i < len; i++) {
        binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
}

// 顺序上传文件
function uploadFilesSequentially(index) {
    if (index >= files.length) {
        // 所有文件上传完成
        showResult(true, `所有 ${files.length} 个文件上传成功！`);
        return;
    }
    
    const file = files[index];
    currentFileName.textContent = file.name;
    
    const CHUNK_SIZE = (1 << 22); // Base64 chunk size
    const READ_CHUNK_SIZE = CHUNK_SIZE / 4 * 3; // 1MB read chunks
    const totalBase64Length = Math.ceil(file.size * 4 / 3);
    const totalChunks = Math.ceil(totalBase64Length / CHUNK_SIZE);
    let currentReadPos = 0;
    let currentChunkIndex = 0;
    const fullMimeType = 'data:' + file.type + ';base64,';
    
    function processNextReadChunk() {
        if (currentReadPos >= file.size) {
            // All data read and sent
            return;
        }
        
        const end = Math.min(currentReadPos + READ_CHUNK_SIZE, file.size);
        const slice = file.slice(currentReadPos, end);
        const reader = new FileReader();
        
        reader.onload = function(e) {
            const arrayBuffer = e.target.result;
            const base64Part = arrayBufferToBase64(arrayBuffer);
            
            // Send sub-chunks from this base64 part
            let partIndex = 0;
            
            function sendNextSubChunk() {
                if (partIndex >= base64Part.length) {
                    // Done with this read chunk, process next
                    currentReadPos = end;
                    processNextReadChunk();
                    return;
                }
                
                const subEnd = Math.min(partIndex + CHUNK_SIZE, base64Part.length);
                const subChunk = base64Part.slice(partIndex, subEnd);
                
                const action = (currentChunkIndex === 0 ? "/api/file-update" : "/api/file-update-chunk");

                const payload = {
                    data: subChunk,
                    fn: file.name,
                    chunkIndex: currentChunkIndex,
                    totalChunks: totalChunks
                };
                
                if (currentChunkIndex === 0) {
                    payload.mimeType = fullMimeType;
                }
                
                fetch(action, {
                    method: "POST",
                    body: JSON.stringify(payload)
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }
                    return response.json();
                })
                .then(data => {
                    if (!data.ok) {
                        throw new Error(`PYTHON error! status: ${JSON.stringify(data)}`);
                    }
                    currentChunkIndex++;
                    const progress = Math.round((currentChunkIndex / totalChunks) * 100);
                    currentProgress.style.width = `${progress}%`;
                    currentPercentage.textContent = `U ${currentChunkIndex}/${totalChunks}`;
                    
                    if (currentChunkIndex >= totalChunks) {
                        // All chunks sent
                        const overallPercent = Math.round(((index + 1) / files.length) * 100);
                        overallProgress.style.width = `${overallPercent}%`;
                        overallPercentage.textContent = `${overallPercent}%`;
                        
                        setTimeout(() => {
                            uploadFilesSequentially(index + 1);
                        }, 300);
                    } else {
                        partIndex = subEnd;
                        sendNextSubChunk();
                    }
                })
                .catch(error => {
                    console.error('上传失败:', error.stack);
                    showResult(false, `文件 "${file.name}" 上传失败: ${error.message}`);
                });
            }
            
            sendNextSubChunk();
        };
        
        reader.onerror = function(e) {
            const err = e.target.error;
            console.error('读取失败:', err);
            showResult(false, `文件 "${file.name}" 读取失败: ${err.message}`);
        };
        
        reader.readAsArrayBuffer(slice);
    }
    
    processNextReadChunk();
}

// 重置进度显示
function resetProgress() {
    overallProgress.style.width = '0%';
    overallPercentage.textContent = '0%';
    currentProgress.style.width = '0%';
    currentPercentage.textContent = '0%';
    currentFileName.textContent = '准备中...';
}

// 显示上传结果
function showResult(isSuccess, message) {
    progressContainer.classList.add('hidden');
    resultContainer.classList.remove('hidden');
    
    if (isSuccess) {
        resultContainer.className = 'bg-green-50 border border-green-200 text-green-800 rounded-xl p-6 mb-8';
        resultContainer.innerHTML = `
            <div class="flex items-center">
                <i class="fa fa-check-circle text-2xl text-green-500 mr-3"></i>
                <h3 class="text-lg font-medium">上传成功</h3>
            </div>
            <p class="mt-2">${message}</p>
            <button id="upload-more-btn" class="mt-4 text-primary hover:text-primary/80 font-medium">
                <i class="fa fa-plus-circle mr-1"></i>上传更多文件
            </button>
        `;
        
        // 上传更多文件按钮事件
        document.getElementById('upload-more-btn').addEventListener('click', () => {
            resultContainer.classList.add('hidden');
            files = [];
            updateFileList();
            fileList.classList.add('hidden');
            uploadBtn.disabled = true;
        });
    } else {
        resultContainer.className = 'bg-red-50 border border-red-200 text-red-800 rounded-xl p-6 mb-8';
        resultContainer.innerHTML = `
            <div class="flex items-center">
                <i class="fa fa-exclamation-circle text-2xl text-red-500 mr-3"></i>
                <h3 class="text-lg font-medium">上传失败</h3>
            </div>
            <p class="mt-2">${message}</p>
            <button id="retry-btn" class="mt-4 text-primary hover:text-primary/80 font-medium">
                <i class="fa fa-refresh mr-1"></i>重试
            </button>
        `;
        
        // 重试按钮事件
        document.getElementById('retry-btn').addEventListener('click', startUpload);
    }
}

// 辅助函数：格式化文件大小
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// 辅助函数：获取文件扩展名
function getFileExtension(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    // 常见文件类型对应的FontAwesome图标前缀
    const iconTypes = {
        'pdf': 'pdf-o',
        'doc': 'word-o',
        'docx': 'word-o',
        'xls': 'excel-o',
        'xlsx': 'excel-o',
        'ppt': 'powerpoint-o',
        'pptx': 'powerpoint-o',
        'jpg': 'image-o',
        'jpeg': 'image-o',
        'png': 'image-o',
        'gif': 'image-o',
        'zip': 'zip-o',
        'rar': 'archive-o',
        'txt': 'text-o',
        'mp3': 'audio-o',
        'mp4': 'video-o'
    };
    return iconTypes[ext] || null;
}