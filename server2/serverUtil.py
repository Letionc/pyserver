import socket
import mimetypes
from time import time, time_ns, localtime, struct_time

def get_my_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    return s.getsockname()[0]

def get_time_formatted() -> str:
    tm: struct_time = localtime(time())
    return f"{tm.tm_year}-{tm.tm_mon}-{tm.tm_mday} {tm.tm_hour}:{tm.tm_min}:{tm.tm_sec}"

def get_content_type(file_path: str):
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