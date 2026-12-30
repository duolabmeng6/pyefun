"""用本地 Chromium / Chrome 和同版本 ChromeDriver 验收 Selenium 中文接口。

显式运行 python -m pytest -q tests/集成/check_浏览器.py。需要 selenium>=4.11。
可通过 CHROME_BIN 和 CHROMEDRIVER 指定程序路径，未设置时从 PATH 查找。
"""

import os
import runpy
import shutil
from base64 import b64decode
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import pytest

pytestmark = pytest.mark.integration


def _查找程序(变量名, *候选):
    if os.environ.get(变量名):
        候选 = (os.environ[变量名],)
    for 名称 in 候选:
        路径 = shutil.which(名称)
        if 路径:
            return 路径
    pytest.fail(f"请安装本地程序并设置 {变量名}，未找到 {'、'.join(候选)}")


@pytest.fixture
def 临时目录():
    with TemporaryDirectory(prefix="pyefun-chrome-") as 目录:
        yield Path(目录)


@pytest.fixture
def 本机环境(临时目录, monkeypatch):
    程序 = _查找程序("CHROME_BIN", "chromium", "chromium-browser", "google-chrome", "chrome")
    # GitHub 托管运行器也可能只设置驱动所在目录。
    驱动目录 = os.environ.get("CHROMEWEBDRIVER")
    驱动 = _查找程序("CHROMEDRIVER", os.path.join(驱动目录 or "", "chromedriver"))
    monkeypatch.setenv("SE_OFFLINE", "true")
    monkeypatch.setenv("SE_CHROMEDRIVER", 驱动)
    monkeypatch.setenv("NO_PROXY", "localhost,127.0.0.1,::1")
    monkeypatch.setenv("no_proxy", "localhost,127.0.0.1,::1")
    monkeypatch.setenv("HOME", str(临时目录))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(临时目录 / "配置"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(临时目录 / "缓存"))
    monkeypatch.setenv("CHROME_BINARY", 程序)
    monkeypatch.setenv("CHROMEDRIVER", 驱动)
    monkeypatch.setenv("PATH", str(Path(驱动).parent), prepend=os.pathsep)
    return 程序, 驱动


@pytest.fixture
def 启动(临时目录, 本机环境):
    """每个用例启动一个独立实例，不连接既有浏览器，不调用驱动下载器。"""
    from pyefun.seleniumUtil import 浏览器类

    程序, 驱动 = 本机环境
    浏览器 = 浏览器类()

    def 打开(**设置):
        assert 浏览器.打开chrome(
            驱动路径=驱动,
            谷歌浏览器路径=程序,
            谷歌浏览器数据目录=str(临时目录 / "独立用户目录"),
            无头模式=True,
            隐藏自动化提示=False,
            代理="127.0.0.1:9",
            user_agent="PyEfun-Offline/2.0",
            **设置,
        )
        浏览器.置页面超时时间(10)
        return 浏览器

    try:
        yield 打开
    finally:
        if hasattr(浏览器, "浏览器"):
            浏览器.退出()


@pytest.fixture
def 页面():
    """仅在回环地址提供内存中的测试页和一张 1×1 图片。"""
    请求 = []
    资源 = {
        "/pixel.gif": ("image/gif", b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=="))
    }

    class 处理器(BaseHTTPRequestHandler):
        def do_GET(self):
            请求.append(self.path)
            if self.path not in 资源:
                self.send_error(404)
                return
            类型, 内容 = 资源[self.path]
            self.send_response(200)
            self.send_header("Content-Type", 类型)
            self.send_header("Content-Length", str(len(内容)))
            self.end_headers()
            self.wfile.write(内容)

    with ThreadingHTTPServer(("127.0.0.1", 0), 处理器) as 服务:

        def 构造(内容, *, 文档类型="<!doctype html>"):
            资源["/"] = ("text/html; charset=utf-8", (文档类型 + 内容).encode())
            return f"http://127.0.0.1:{服务.server_port}/"

        线程 = Thread(target=服务.serve_forever, args=(0.05,))
        线程.start()
        try:
            yield 构造, 请求
        finally:
            服务.shutdown()
            线程.join()


def test_中文输入选择与弹窗拦截(页面, 启动):
    浏览器 = 启动(禁用弹窗=True)
    构造, _ = 页面
    地址 = 构造("""
    <title>本地页</title>
    <input id="关键词" name="query">
    <select id="类别"><option value="a">甲</option><option value="b">乙</option></select>
    <button class="确认" onclick="document.title=document.querySelector('input').value
      + document.querySelector('select').value">确定</button>
    <p id="状态"></p>
    <script>document.querySelector('p').textContent = window.open('about:blank') ? '已开' : '拦截'</script>
    """)
    assert 浏览器.浏览网页(地址, 隐藏Navigator=False)
    assert 浏览器.等待元素加载(1, "关键词", 等待秒数=2)
    assert 浏览器.等待元素显示(等待时间=2, className="确认")
    assert 浏览器.取元素从id("状态").取文本() == "拦截"
    assert len(浏览器.取所有页面句柄()) == 1
    assert 浏览器.运行JS("return navigator.userAgent") == "PyEfun-Offline/2.0"
    assert 浏览器.取元素从name("query")[0].输入("中文 + 空格")
    assert 浏览器.取元素从id("类别").下拉框选择值("b")
    assert 浏览器.取元素从css_selector("button.确认")[0].点击()
    assert 浏览器.取页面标题() == "中文 + 空格b"
    assert 浏览器.取元素从id("不存在") is False
    assert 浏览器.截图png().startswith(b"\x89PNG")


def test_超长报表滚动到四边并保留另一轴(页面, 启动):
    浏览器 = 启动()
    构造, _ = 页面

    def 边距():
        return 浏览器.运行JS("""
            const 页 = document.scrollingElement;
            const 表 = document.querySelector("main").getBoundingClientRect();
            return [表.left, 表.top, 页.clientWidth - 表.right, 页.clientHeight - 表.bottom];
        """)

    for 文档类型, 方向 in [("<!doctype html>", "ltr"), ("", "ltr"), ("<!doctype html>", "rtl")]:
        页面地址 = 构造(
            f'<html dir="{方向}"><style>body {{margin:0}} main {{width:24000px;height:32000px}}</style>'
            "<main>订单明细</main>",
            文档类型=文档类型,
        )
        assert 浏览器.浏览网页(页面地址, 隐藏Navigator=False)
        assert 浏览器.滚动条靠左() and 浏览器.滚动条靠顶()
        assert 边距()[:2] == [0, 0]
        assert 浏览器.滚动条靠底()
        左, 上, 右, 下 = 边距()
        assert 左 == 下 == 0 and 上 < -10000 and 右 < -10000
        assert 浏览器.滚动条靠右()
        assert 边距()[2:] == [0, 0]
        assert 浏览器.滚动条靠顶()
        assert 边距()[1:3] == [0, 0]
        assert 浏览器.滚动条靠左()
        assert 边距()[:2] == [0, 0]


@pytest.mark.parametrize("禁脚本", [False, True])
@pytest.mark.parametrize("禁图片", [False, True])
def test_本地页面的脚本与图片开关(页面, 启动, 禁脚本, 禁图片):
    浏览器 = 启动(禁止Javascript=禁脚本, 禁止加载图片=禁图片)
    构造, 请求 = 页面
    地址 = 构造("""
    <title>未执行</title>
    <script>document.title = '执行'</script>
    <img id="样图" src="/pixel.gif">
    """)
    浏览器.浏览网页(地址, 隐藏Navigator=False)
    assert 浏览器.取页面标题() == ("未执行" if 禁脚本 else "执行")
    assert 浏览器.取元素从id("样图").取属性值("naturalWidth") == ("0" if 禁图片 else "1")
    assert ("/pixel.gif" in 请求) is not 禁图片


@pytest.mark.parametrize("文件名", ["浏览器自动化测试", "浏览器隐藏特征", "函数计算上运行"])
def test_实际运行浏览器示例(文件名, 本机环境, monkeypatch, capsys):
    目录 = Path(__file__).resolve().parents[2] / "示例代码/浏览器操作"
    monkeypatch.syspath_prepend(str(目录))
    示例 = runpy.run_path(str(目录 / f"{文件名}.py"))
    if "handler" in 示例:
        assert 示例["handler"](None, None) == "PyEfun"
        return

    示例["main"]()
    输出 = capsys.readouterr().out.splitlines()
    if 文件名 == "浏览器自动化测试":
        assert any("本地搜索" in 行 for 行 in 输出)
        assert "pyefun" in 输出
    else:
        assert any(行.startswith("浏览器语言 ") and len(行.split()) == 2 for 行 in 输出)
