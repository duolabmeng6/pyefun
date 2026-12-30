"""仅在运行示例时启动本机临时网页，不对外提供磁盘文件。"""

import os
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from shutil import which
from threading import Thread


@contextmanager
def 本地页面(网页: str):
    内容 = ("<!doctype html>" + 网页).encode("utf-8")

    class 处理器(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(内容)))
            self.end_headers()
            self.wfile.write(内容)

        def log_message(self, format, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), 处理器) as 服务:
        线程 = Thread(target=服务.serve_forever, args=(0.05,))
        线程.start()
        try:
            yield f"http://127.0.0.1:{服务.server_port}/"
        finally:
            服务.shutdown()
            线程.join()


@contextmanager
def 浏览本地页面(网页: str):
    from selenium.webdriver import ChromeOptions

    from pyefun.seleniumUtil import 浏览器类

    驱动 = os.getenv("CHROMEDRIVER") or which("chromedriver")
    if not 驱动:
        raise RuntimeError("请将 chromedriver 加入 PATH 或指定 CHROMEDRIVER")
    选项 = ChromeOptions()
    选项.add_argument("--headless")
    if 程序 := os.getenv("CHROME_BINARY"):
        选项.binary_location = 程序
    浏览器 = 浏览器类()
    浏览器.获取本地chrome(驱动, 选项)
    try:
        with 本地页面(网页) as 地址:
            浏览器.浏览网页(地址, 隐藏Navigator=False)
            yield 浏览器
    finally:
        浏览器.退出()
