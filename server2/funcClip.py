import json
from clipboard import copy, paste
from .serverUtil import *


def func_clipboard_paste(self, post_body, fileDownDir):
    text: str = paste()
    self.wfile.write(
        json.dumps({"time": get_time_formatted(), "ret": text, "ok": True}).encode("utf-8")
    )

def func_clipboard_copy(self, post_body, fileDownDir):
    data: str = post_body["data"]
    copy(data)
    self.wfile.write(json.dumps({"time": get_time_formatted(), "ok": True}).encode("utf-8"))
