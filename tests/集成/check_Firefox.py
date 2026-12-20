"""使用 PATH 中的 Firefox 和 geckodriver，在独立会话中读取本地文件。"""

import shutil

import pytest

pytestmark = pytest.mark.integration


def test_Firefox读取中文页面(tmp_path, monkeypatch):
    from pyefun.seleniumUtil import 浏览器类

    驱动 = shutil.which("geckodriver")
    assert 驱动 and shutil.which("firefox"), "请安装 Firefox 和 geckodriver 并加入 PATH"
    monkeypatch.setenv("SE_GECKODRIVER", 驱动)
    monkeypatch.setenv("SE_OFFLINE", "true")
    monkeypatch.setenv("SE_AVOID_STATS", "true")
    monkeypatch.setenv("NO_PROXY", "localhost,127.0.0.1,::1")
    monkeypatch.setenv("no_proxy", "localhost,127.0.0.1,::1")
    monkeypatch.setenv("HOME", str(tmp_path))
    页面 = tmp_path / "中文页面.html"
    页面.write_text(
        '<meta charset="utf-8"><title>本地页</title><p id="状态">已加载</p>', encoding="utf-8"
    )
    浏览器 = 浏览器类()
    浏览器.获取本地Firefox()
    try:
        浏览器.置页面超时时间(10)
        assert 浏览器.浏览网页(页面.as_uri(), 隐藏Navigator=False)
        assert 浏览器.取页面标题() == "本地页"
        assert 浏览器.取元素从id("状态").取文本() == "已加载"
    finally:
        浏览器.退出()
