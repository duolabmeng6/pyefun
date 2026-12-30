"""HTTP 返回成功后，断流和进度回调异常也不能破坏目标文件。"""

import gzip
import sys
from io import BytesIO
from unittest.mock import MagicMock

import pytest
import requests
from urllib3.response import HTTPResponse

from pyefun.模块.文件下载 import 下载文件, 下载文件进度条


@pytest.mark.parametrize("入口", ["下载文件", "进度条", "Selenium"])
@pytest.mark.parametrize("压缩", [False, True])
@pytest.mark.parametrize("已知长度,截断", [(True, True), (True, False), (False, False)])
def test_底层默认不检查长度时按传输字节核对(tmp_path, monkeypatch, 入口, 压缩, 已知长度, 截断):
    路径 = tmp_path / "文件.bin"
    路径.write_bytes(b"old")
    内容 = b"data" * 8192
    数据 = gzip.compress(内容) if 压缩 else 内容
    响应 = requests.Response()
    响应.status_code = 200
    if 压缩:
        响应.headers["Content-Encoding"] = "gzip"
    if 已知长度:
        响应.headers["Content-Length"] = str(len(数据))
    if 截断:
        数据 = 数据[:-4]
    响应.raw = HTTPResponse(
        body=BytesIO(数据),
        headers=响应.headers,
        preload_content=False,
        enforce_content_length=False,
    )
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: 响应)
    if 入口 == "Selenium":
        pytest.importorskip("selenium")
        from pyefun.seleniumUtil.seleniumUtil import 下载文件 as 浏览器下载

        assert 浏览器下载("模拟", 路径) == (None if 截断 else 路径)
    else:
        monkeypatch.setitem(sys.modules, "tqdm", MagicMock())
        下载 = 下载文件 if 入口 == "下载文件" else 下载文件进度条
        if 截断:
            with pytest.raises(requests.exceptions.ChunkedEncodingError):
                下载("模拟", 路径)
        else:
            assert 下载("模拟", 路径)
    assert 路径.read_bytes() == (b"old" if 截断 else 内容)
    assert list(tmp_path.iterdir()) == [路径]


@pytest.mark.parametrize("入口", ["下载文件", "进度条", "Selenium"])
@pytest.mark.parametrize("已有", [False, True])
def test_中断时保留原件且首次下载不留半成品(tmp_path, monkeypatch, 入口, 已有):
    路径 = tmp_path / "文件.bin"
    if 已有:
        路径.write_bytes(b"old")

    def 响应块():
        yield b"new"
        raise requests.exceptions.ChunkedEncodingError("模拟断流")

    请求 = MagicMock()
    响应 = 请求.return_value.__enter__.return_value
    响应.headers = {}
    响应.iter_content.return_value = 响应块()
    monkeypatch.setattr(requests, "get", 请求)
    if 入口 == "Selenium":
        pytest.importorskip("selenium")
        from pyefun.seleniumUtil.seleniumUtil import 下载文件 as 浏览器下载

        assert 浏览器下载("模拟", 路径) is None
    else:
        monkeypatch.setitem(sys.modules, "tqdm", MagicMock())
        下载 = 下载文件 if 入口 == "下载文件" else 下载文件进度条
        with pytest.raises(requests.exceptions.ChunkedEncodingError):
            下载("模拟", 路径)
    assert list(tmp_path.iterdir()) == ([路径] if 已有 else [])
    if 已有:
        assert 路径.read_bytes() == b"old"


def test_回调取消前后旧文件都可读(tmp_path, monkeypatch):
    路径 = tmp_path / "文件.bin"
    路径.write_bytes(b"old")
    请求 = MagicMock()
    响应 = 请求.return_value.__enter__.return_value
    响应.headers = {"content-length": "6"}
    响应.iter_content.return_value = [b"123", b"456"]
    monkeypatch.setattr(requests, "get", 请求)

    def 取消(百分比, *其余):
        assert 百分比 == 50 and 路径.read_bytes() == b"old"
        raise RuntimeError("用户取消")

    with pytest.raises(RuntimeError, match="用户取消"):
        下载文件("模拟", 路径, 取消)
    assert 路径.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [路径]


@pytest.mark.parametrize("编码", ["gzip", "identity"])
def test_下载进度与文件字节使用相同口径(tmp_path, monkeypatch, 编码):
    路径 = tmp_path / "商品清单.csv"
    文件 = "茶叶,6\n".encode() * 40000
    传输 = gzip.compress(文件) if 编码 == "gzip" else 文件

    def 请求(*参数, **选项):
        响应 = requests.Response()
        响应.status_code = 200
        响应.headers.update({"Content-Encoding": 编码, "Content-Length": str(len(传输))})
        响应.raw = HTTPResponse(body=BytesIO(传输), headers=响应.headers, preload_content=False)
        return 响应

    monkeypatch.setattr(requests, "get", 请求)
    进度 = []
    assert 下载文件("模拟", 路径, lambda *值: 进度.append(值))
    assert 路径.read_bytes() == 文件
    assert len(进度) > 1 and 进度[-1][1] == round(len(文件) / 2**20, 2)
    if 编码 == "gzip":
        assert all(百分比 == 总量 == 秒 == 0 for 百分比, _, 总量, _, 秒 in 进度)
    else:
        assert 进度[0][0] < 100 == 进度[-1][0]

    模块 = MagicMock()
    monkeypatch.setitem(sys.modules, "tqdm", 模块)
    assert 下载文件进度条("模拟", 路径)
    进度条 = 模块.tqdm.return_value.__enter__.return_value
    assert 进度条.total == (None if 编码 == "gzip" else len(文件))
    assert sum(调用.args[0] for 调用 in 进度条.update.call_args_list) == len(文件)
