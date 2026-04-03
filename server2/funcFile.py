import base64
import json
from .serverUtil import *


def func_file_update(self, post_body, fileDownDir):
    fileName: str = post_body["fn"]
    data: str = post_body["data"]
    with open(fileDownDir + fileName, "wb") as f:
        f.write(base64.b64decode(data))
    self.wfile.write(json.dumps({"time": get_time_formatted(), "ok": True}).encode("utf-8"))

def func_file_update_chunk(self, post_body, fileDownDir):
    fileName: str = post_body["fn"]
    data: str = post_body["data"]
    with open(fileDownDir + fileName, "ab") as f:
        f.write(base64.b64decode(data))
    self.wfile.write(json.dumps({"time": get_time_formatted(), "ok": True}).encode("utf-8"))
