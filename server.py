import base64
import json
import mimetypes
import os
import socket
import urllib.parse
from time import time, time_ns, localtime, struct_time

# from urllib.parse import urlparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer

from clipboard import copy, paste
# from pointer import Pointer

def get_my_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    return s.getsockname()[0]

hostip: str = socket.gethostbyname(socket.gethostname())
hostip = get_my_ip()
host: tuple[str, int] = (hostip, 80)
fileDir: str = r"E:/pyserver/"
fileDownDir: str = r"E:/pyserver/loaded/"

def get_time_formatted() -> str:
    tm: struct_time = localtime(time())
    return f"{tm.tm_year}-{tm.tm_mon}-{tm.tm_mday} {tm.tm_hour}:{tm.tm_min}:{tm.tm_sec}"

def get_content_type(name):
    file_path = fileDir + name
    content_type, encoding = mimetypes.guess_type(file_path)
    if content_type:
        return f"{content_type}"
    else:
        return "text/html"

def is_file_exist(filepath: str) -> bool:
    try:
        with open(filepath, "r"):
            pass
        return True
    except FileNotFoundError:
        return False

def is_file_no_exist(filepath: str) -> bool:
    try:
        with open(filepath, "r"):
            pass
        return False
    except FileNotFoundError:
        return True

class MyRequest(BaseHTTPRequestHandler):
    timeout = 2.0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def do_GET(self):
        print(f"GET request : ip {self.client_address} path {self.path}")
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            with open(fileDir + "index.html", "rb") as f:
                content = f.read()
            """content = content.replace(
                '</body>', self.get_directory('.') + '</body>')"""
            # 里面需要传入二进制数据
            self.wfile.write(content)
        else:
            try:
                path = fileDir + urllib.parse.unquote(self.path[1:])
                if os.path.isdir(path):
                    self.send_response(200)
                    self.send_header("Content-type", "text/html")
                    self.end_headers()
                    self.wfile.write(self.get_directory(path).encode("utf-8"))
                else:
                    with open(path, "rb") as f:
                        self.send_response(200)
                        self.send_header("Content-type", get_content_type(path))
                        self.end_headers()
                        while True:
                            chunk: bytes = f.read(1048576)  # 分块读取
                            if chunk == b"":
                                break
                            self.wfile.write(chunk)
            except FileNotFoundError:
                self.send_response(404)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(
                    b'<head><meta charset="UTF-8"><title>code 404</title><style>@keyframes q{0%{'
                    b"opacity:0;transform:translateX(-50px)}100%{opacity:1;transform:translateX("
                    b"0)}}*{animation-name:q;animation-duration:1s;text-align:center;}body{"
                    b"width:100vw;height:100vh;overflow:hidden;display:flex;align-content: "
                    b"center;justify-content: center;flex-wrap: wrap;align-items: center;}#box{"
                    b"padding:30px;background-color:#eee;color:#00f;border-radius:10px;border:1px "
                    b'solid #000;}</style></head><body><div id="box"><h1>404 File Not '
                    b"Found</h1></div></body>"
                )
            except ConnectionResetError:
                print(f"Client disconnected: {self.client_address}")
            except Exception as e:
                self.send_error(500, str(e))

    def func_file_update(self, post_body, data):
        fileName: str = post_body["fn"]
        with open(fileDownDir + fileName, "wb") as f:
            f.write(base64.b64decode(data))
        self.wfile.write(json.dumps({"time": get_time_formatted(), "ok": True}).encode("utf-8"))

    def func_file_update_chunk(self, post_body, data):
        fileName: str = post_body["fn"]
        with open(fileDownDir + fileName, "ab") as f:
            f.write(base64.b64decode(data))
        self.wfile.write(json.dumps({"time": get_time_formatted(), "ok": True}).encode("utf-8"))

    def func_func_eval(self, post_body, data):
        exec(data)
        self.wfile.write(json.dumps({"time": get_time_formatted(), "ok": True}).encode("utf-8"))

    def func_clipboard_paste(self, post_body, data):
        text: str = paste()
        self.wfile.write(
            json.dumps({"time": get_time_formatted(), "ret": text, "ok": True}).encode("utf-8")
        )

    def func_clipboard_copy(self, post_body, data):
        copy(data)
        self.wfile.write(json.dumps({"time": get_time_formatted(), "ok": True}).encode("utf-8"))

    def do_POST(self):
        trans_table: dict = {
            "file-update": self.func_file_update,
            "file-update-chunk": self.func_file_update_chunk,
            "func-eval": self.func_func_eval,
            "clipboard-paste": self.func_clipboard_paste,
            "clipboard-copy": self.func_clipboard_copy,
        }
        print(f"post {self.client_address}")
        content_length = int(self.headers["Content-Length"])
        post_body: dict = json.loads(self.rfile.read(content_length).decode("utf-8"))
        # print(str(post_body))
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()

        try:
            action: str = post_body["action"]
            data: str = ""
            if "data" in post_body.keys():
                data = post_body["data"]
            func = trans_table[action]
            func(post_body=post_body, data=data)
        except Exception as err:
            self.wfile.write(
                json.dumps(
                    {"error": str(err), "time": get_time_formatted(), "ok": False}
                ).encode("utf-8")
            )
            print(f"<{get_time_formatted()}> ERROR: {err}")

    def parse_query(self):
        self.queryString = urllib.parse.unquote(self.path.split("?", 1)[1])
        self.queries = urllib.parse.parse_qs(self.queryString)
        print(self.queries)

    def get_directory(self, path) -> str:
        try:
            List = os.listdir(path)
        except OSError:
            self.send_error(HTTPStatus.NOT_FOUND, "No permission to list directory")
            return ""
        List.sort(key=lambda a: a.lower())
        r = []
        displaypath = os.path.abspath(path)
        title = "%s" % displaypath
        r.append(
            '<head><meta charset="UTF-8"><title>Dir %s</title><style>@keyframes q{0%%{'
            "opacity:0;transform:translateX(-50px)}100%%{opacity:1;transform:translateX(0)}}*{"
            "animation-name:q;animation-duration:1s;text-align:center;}.G{"
            "display:block;text-decoration:none;color:#000;border:1px solid "
            "#111;border-radius:10px;margin-block:5px;background-color:#ddd}body{"
            "min-width:100vw;min-height:100vh;display:flex;align-content: "
            "center;justify-content: center;flex-wrap: wrap;align-items: center;}#box{"
            "padding:30px;background-color:#eee;color:#00f;border-radius:10px;border:1px solid "
            '#000;}</style></head><body><div id="box">' % title
        )
        r.append('<h1><a href="../">Dir</a> %s</h1>' % title)

        for name in List:
            fullname = os.path.join(path, name)
            displayname = linkname = name
            # Append / for directories or @ for symbolic links
            if os.path.isdir(fullname):
                displayname = name + "/"
                linkname = name + "/"
            if os.path.islink(fullname):
                displayname = name + "@"
                # Note: a link to a directory displays with @ and links with /
            r.append('<a href="./%s" class="G">%s</a>' % (linkname, displayname))
        r.append("</div></body>")
        return "".join(r)


if __name__ == "__main__":
    server = HTTPServer(host, MyRequest)
    try:
        print("Starting server")
        print("我们的电脑式服务器在 http://%s:%s 处运行，通过此网址访问" % host)
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
        print("Safety exited.")
    except (OSError, BrokenPipeError):
        pass
