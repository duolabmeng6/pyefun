"""本地 HTTP 测试服务覆盖请求方式、重定向、代理、Cookie 和异常。"""

import json
import threading
import warnings
from http.cookiejar import LoadError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import requests

from pyefun.核心易函数支持库.网络请求 import eRequests, 屏蔽Requests中的警告信息, 网址_取域名


class _处理器(BaseHTTPRequestHandler):
    def _回复(self):
        内容 = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        结果 = json.dumps(
            {
                "消息": "中文",
                "方法": self.command,
                "类型": self.headers.get("Content-Type", ""),
                "标记": self.headers.get("X-Test", ""),
                "Cookie": self.headers.get("Cookie", ""),
                "正文": 内容.decode("utf-8"),
            },
            ensure_ascii=False,
        ).encode()
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/target")
        else:
            self.send_response(404 if self.path == "/missing" else 200)
        if self.path == "/login":
            self.send_header("Set-Cookie", "lang=zh; Max-Age=3600; Path=/")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(结果)))
        self.send_header("X-Method", self.command)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(结果)

    do_GET = do_DELETE = do_OPTIONS = do_HEAD = do_POST = _回复

    def log_message(self, *args):
        """避免输出测试请求地址。"""


@pytest.fixture
def 地址(monkeypatch):
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    with ThreadingHTTPServer(("127.0.0.1", 0), _处理器) as 服务:
        线程 = threading.Thread(target=服务.serve_forever, args=(0.02,), daemon=True)
        线程.start()
        try:
            yield f"http://127.0.0.1:{服务.server_port}"
        finally:
            服务.shutdown()
            线程.join(timeout=3)


def test_URL和警告():
    assert 网址_取域名("https://example.test:8123/目录?q=a") == "example.test:8123"
    assert 网址_取域名("目录") == ""
    with warnings.catch_warnings(record=True) as 日志:
        warnings.simplefilter("always")
        屏蔽Requests中的警告信息()
        warnings.warn_explicit("资源", ResourceWarning, "request.py", 1, module="requests.sessions")
        warnings.warn_explicit("TLS", UserWarning, "request.py", 2, module="requests.sessions")
        assert [str(记录.message) for 记录 in 日志] == ["TLS"]


def test_域名保留完整网络位置():
    assert 网址_取域名("//店员@例子.测试:8080/商品;页=2?查=水#第一条") == "店员@例子.测试:8080"
    assert 网址_取域名("https://[::1]:8443/结算;本店") == "[::1]:8443"
    assert 网址_取域名("https://店铺.测试?回调=//example.org/") == "店铺.测试"
    assert 网址_取域名("//SHOP.test#第一条") == "SHOP.test"
    assert 网址_取域名("//\t主\n机/订单") == "主机"
    assert 网址_取域名("https:/\r/分店.测试/") == "分店.测试"
    assert 网址_取域名("my+app://顾客@A-2.example:名称/") == "顾客@A-2.example:名称"
    assert 网址_取域名("https://example.org;参数/") == "example.org;参数"
    assert 网址_取域名("目录//example.org/") == ""
    assert 网址_取域名("订单;页=2?地址=https://example.org/") == ""
    with pytest.raises(ValueError):
        网址_取域名("https://[::1/未闭合")
    with pytest.raises(ValueError):
        网址_取域名("https://主机：8080/全角冒号")


def test_访问和响应属性(地址):
    with eRequests(访问失败重试次数=1, 全局头信息={"X-Test": "全局".encode().hex()}) as 客户端:
        客户端.设置全局HTTP代理("http://127.0.0.1:0")
        响应 = 客户端.get(地址, 附加头信息="X-Test: a:b\r\nCookie: key=value", 不使用代理访问=True)
        assert 响应.状态码 == 200 and not 响应.访问失败
        assert 响应.url == 地址 + "/"
        assert 响应.编码 == "utf-8"
        assert 响应.内容 == 响应.字节集 == 响应.文本.encode()
        assert "中文" in 响应.文本
        assert 响应.头信息["x-method"] == "GET"
        assert 响应.json()["标记"] == "a:b"
        assert 响应.json()["Cookie"] == "key=value"
        客户端.设置全局HTTP代理("")
        assert 客户端.get(地址).json()["标记"] == "全局".encode().hex()
        assert 客户端.get(地址).json()["Cookie"] == ""
        assert 客户端.get(地址 + "/missing").访问失败
        with pytest.raises(KeyError):
            _ = 响应.Location
    with pytest.raises(RuntimeError):
        客户端.get(地址)


def test_请求方法与表单(地址):
    with eRequests() as 客户端:
        响应 = 客户端.head(地址)
        assert 响应.头信息["X-Method"] == "HEAD" and 响应.内容 == b""
        assert 客户端.options(地址).json()["方法"] == "OPTIONS"
        assert 客户端.delete(地址).json()["方法"] == "DELETE"
        assert 客户端.访问(地址, "delete").json()["方法"] == "DELETE"
        表单 = 客户端.post(地址, 发送文本={"a": "b c"}).json()
        assert 表单["方法"] == "POST" and 表单["正文"] == "a=b+c"
        assert 表单["类型"] == "application/x-www-form-urlencoded"
        assert 客户端.post(地址, "a=b").json()["正文"] == "a=b"
        上传 = 客户端.post(地址, 上传文件={"file": ("abc.txt", b"abc")}).json()
        assert 上传["类型"].startswith("multipart/form-data; boundary=")
        assert 'filename="abc.txt"' in 上传["正文"]


def test_重定向(地址):
    with eRequests() as 客户端:
        原响应 = 客户端.get(地址 + "/redirect", 允许重定向=False)
        assert 原响应.状态码 == 302 and not 原响应.访问失败
        assert 原响应.Location == 原响应.重定向URL == "/target"
        assert 客户端.get(地址 + "/redirect").url == 地址 + "/target"


@pytest.mark.parametrize("次数", [0, 2])
def test_两个协议的重试次数及会话隔离(次数):
    with eRequests(访问失败重试次数=次数) as 客户端, eRequests() as 另一客户端:
        for 协议 in ("https://", "http://"):
            适配器 = 客户端.req.adapters[协议]
            assert 适配器.max_retries.total == 次数
            assert 另一客户端.req.adapters[协议].max_retries.total == 0
            assert 适配器 is not 另一客户端.req.adapters[协议]


def test_切换到坏文件时保留原会话再清空(tmp_path):
    路径 = tmp_path / "原文件"
    坏文件 = tmp_path / "坏文件"
    坏文件.write_text("invalid LWP file", encoding="utf-8")
    with eRequests(路径) as 客户端:
        客户端.req.cookies.set("lang", "zh")
        with pytest.raises(LoadError):
            客户端.设置自动管理cookies(坏文件)
        assert 客户端.cookies文件路径 == 路径
        assert 客户端.req.cookies.get("lang") == "zh"
        客户端.设置自动管理cookies("")
        assert not 客户端.req.cookies
    assert not 路径.exists()


def test_按路径持久化cookie(地址, tmp_path):
    路径 = tmp_path / "临时" / "本机.cookie"
    with eRequests(cookies文件路径=路径) as 客户端:
        assert 客户端.get(地址 + "/login").cookies.get("lang") == "zh"
        assert 客户端.get(地址).json()["Cookie"] == "lang=zh"
        客户端.cookies保存到文件()
        assert 路径.exists()
    with eRequests(路径) as 客户端:
        assert 客户端.get(地址).json()["Cookie"] == "lang=zh"
        客户端.设置自动管理cookies("")
        assert 客户端.get(地址).json()["Cookie"] == ""
    路径.write_text("invalid LWP file", encoding="utf-8")
    with pytest.raises(LoadError):
        eRequests(路径)
    assert 路径.read_text(encoding="utf-8") == "invalid LWP file"


def test_请求异常与调试信息(monkeypatch, capsys):
    with eRequests() as 客户端:

        def 连接失败(*args, **kwargs):
            assert kwargs.get("verify", True)
            assert 客户端.req.verify
            assert kwargs["timeout"] == 2
            raise requests.exceptions.SSLError("测试异常")

        monkeypatch.setattr(客户端.req, "request", 连接失败)
        响应 = 客户端.get("https://example.test", 超时=2)
        assert 响应.状态码 == 0 and 响应.访问失败 and 响应.文本 == ""
        assert 响应.内容 == b""
        assert not capsys.readouterr().out
        客户端.关闭调试信息(False)
        客户端.get("https://example.test?key=private", 超时=2, 附加头信息={"Cookie": "id=private"})
        输出 = capsys.readouterr().out
        assert "GET 状态码 0" in 输出 and "private" not in 输出
