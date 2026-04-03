import os
import urllib.parse
from .funcFile import *
from .funcClip import *

from urllib.parse import urlparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer

fileDir: str = os.getcwd() + '/'
fileDownDir: str = fileDir + "loaded/"

class MyRequest(BaseHTTPRequestHandler):
    timeout = 2.0

    trans_table: dict = {
        "/api/file-update": func_file_update,
        "/api/file-update-chunk": func_file_update_chunk,
        "/api/clipboard-paste": func_clipboard_paste,
        "/api/clipboard-copy": func_clipboard_copy,
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def do_GET(self):
        request_path_splited: str = self.path.split('?')
        request_path: str = request_path_splited[0]
        request_data: str = request_path_splited[1].split('&') if len(request_path_splited)>1 else []

        print(f"GET request : ip {self.client_address} path {request_path} data {request_data}")
        if request_path == "/":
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
                path = fileDir + urllib.parse.unquote(request_path[1:])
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
                with open("404.html", "rb") as f:
                    self.wfile.write( f.read() )
            except ConnectionResetError:
                print(f"Client disconnected: {self.client_address}")
            except Exception as e:
                self.send_error(500, str(e))
    
    def do_POST(self):
        print(f"post {self.client_address}")
        content_length = int(self.headers["Content-Length"])
        post_body: dict = json.loads(self.rfile.read(content_length).decode("utf-8"))
        # print(str(post_body))
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()

        try:
            print(self.path)
            func = self.trans_table[self.path]
            func(self=self, post_body=post_body, fileDownDir=fileDownDir)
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

def main(host_ip: str = get_my_ip(), host_port: int = 80):
    host: tuple[str, int] = (host_ip, host_port)
    server: HTTPServer = HTTPServer(host, MyRequest)

    try:
        print("Starting server")
        print("我们的电脑式服务器在 http://%s:%s 处运行，通过此网址访问" % host)
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
        print("Safety exited.")
    except (OSError, BrokenPipeError):
        pass
