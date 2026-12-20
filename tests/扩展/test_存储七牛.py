"""七牛私有读写、下载地址与多页标记。无需安装 SDK 或访问服务。"""

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, call
from urllib.parse import quote

import pytest
import requests

from pyefun import efcFile
from pyefun.文件存储 import 七牛文件存储


def 回执(状态=200):
    return SimpleNamespace(status_code=状态)


@pytest.fixture
def SDK(monkeypatch):
    授权 = Mock()
    授权.private_download_url.return_value = "https://example.invalid/secret?token=private"
    桶 = Mock()
    桶.stat.return_value = {"fsize": 2, "mimeType": "text/plain"}, 回执()
    桶.copy.return_value = None, 回执()
    桶.delete.return_value = None, 回执()
    上传器 = Mock()
    上传器.upload.return_value = {"key": "项目/空文件"}, 回执()
    模块 = SimpleNamespace(Auth=Mock(return_value=授权), BucketManager=Mock(return_value=桶))
    monkeypatch.setitem(sys.modules, "qiniu", 模块)
    monkeypatch.setitem(
        sys.modules,
        "qiniu.services.storage.uploaders",
        SimpleNamespace(FormUploader=Mock(return_value=上传器)),
    )
    下载 = MagicMock()
    下载.return_value.__enter__.return_value = SimpleNamespace(
        status_code=200, iter_content=lambda chunk_size: iter([b"o", b"k"])
    )
    monkeypatch.setattr(requests, "get", 下载)
    return 授权, 桶, 上传器, 下载


def 创建盘(**选项):
    return 七牛文件存储("id", "secret", "sample", "cdn.example.invalid/", 路径前缀="项目", **选项)


def test_取临时链接无网络请求且不打印凭据(SDK, capsys):
    授权, 桶, _, 下载 = SDK
    文件名 = "目录/文 件#1+%.txt"
    地址 = 创建盘(只读=True).取临时链接(文件名, 604800)
    assert 地址 == 授权.private_download_url.return_value
    授权.private_download_url.assert_called_once_with(
        "https://cdn.example.invalid/" + quote("项目/" + 文件名), expires=604800
    )
    桶.stat.assert_not_called()
    下载.assert_not_called()
    assert capsys.readouterr() == ("", "")


def test_签名前编码完整对象名和前缀(SDK):
    授权, 桶, _, 下载 = SDK
    盘 = 创建盘()
    文件名 = "文档/报告 #1+%.txt"
    assert 盘.读取(文件名) == b"ok"
    桶.stat.assert_called_once_with("sample", "项目/" + 文件名)
    授权.private_download_url.assert_called_once_with(
        "https://cdn.example.invalid/" + quote("项目/" + 文件名, safe="/"), expires=3600
    )
    assert 下载.call_args.kwargs["timeout"] > 0
    assert 下载.call_args.kwargs["allow_redirects"] is False
    assert 盘.取MIME类型(文件名) == "text/plain" and 盘.取大小(文件名) == 2


def test_下载失败不返回错误页也不打印签名(SDK, capsys):
    _, 桶, _, 下载 = SDK
    盘 = 创建盘()
    for 状态 in (302, 403, 500, 206):
        下载.return_value.__enter__.return_value.status_code = 状态
        with pytest.raises(OSError):
            盘.读取("x")
    下载.return_value.__enter__.return_value.status_code = 200
    桶.stat.return_value = {"fsize": 3}, 回执()
    with pytest.raises(OSError):
        盘.get("x")
    下载.side_effect = requests.Timeout("error ?token=private")
    with pytest.raises(OSError) as 错误:
        盘.get("x")
    assert "private" not in str(错误.value)
    assert capsys.readouterr() == ("", "")


def test_流式下载中断无残留且隐藏签名(SDK, tmp_path):
    def 中断(chunk_size):
        assert 0 < chunk_size <= 1024**2
        yield b"o"
        raise requests.Timeout("error ?token=private")

    下载 = SDK[-1]
    下载.return_value.__enter__.return_value.iter_content = 中断
    with pytest.raises(OSError) as 错误:
        创建盘().下载文件("a", tmp_path / "a")
    assert "private" not in str(错误.value)
    assert 下载.call_args.kwargs["stream"] is True
    下载.return_value.__exit__.assert_called_once()
    assert not list(tmp_path.iterdir())


def test_缺失与访问失败有区别(SDK):
    _, 桶, _, 下载 = SDK
    盘 = 创建盘()
    桶.stat.return_value = None, 回执(612)
    assert not 盘.存在("x")
    with pytest.raises(FileNotFoundError):
        盘.读取("x")
    for 状态 in (401, 500, 631, -1):
        桶.stat.return_value = None, 回执(状态)
        with pytest.raises(OSError):
            盘.存在("x")
    下载.assert_not_called()


def test_英文参数和空字节上传(SDK):
    授权, _, 上传器, _ = SDK
    盘 = efcFile.QiniuFileStorage(
        access_key="id",
        secret_key="secret",
        bucket_name="sample",
        domain="https://cdn.example.invalid",
        path_prefix="项目/",
    )
    assert 盘.put(key="空文件", data=b"")
    授权.upload_token.assert_called_once_with("sample", "项目/空文件")
    assert 上传器.upload.call_args.kwargs["key"] == "项目/空文件"
    assert 上传器.upload.call_args.kwargs["data_size"] == 0
    上传器.upload.return_value = None, 回执(401)
    with pytest.raises(OSError):
        盘.写入("空文件", b"x")


def test_多页和循环标记(SDK):
    _, 桶, _, _ = SDK
    盘 = 创建盘()
    第一页 = (
        {"marker": "next", "items": [{"key": "项目/目录/a"}, {"key": "别处/b"}]},
        False,
        回执(),
    )
    桶.list.side_effect = [第一页, ({"items": [{"key": "项目/目录/b"}]}, True, 回执())]
    assert 盘.list("目录/") == ["目录/a", "目录/b"]
    assert 桶.list.call_args_list == [
        call("sample", prefix="项目/目录/", marker=None),
        call("sample", prefix="项目/目录/", marker="next"),
    ]
    桶.list.side_effect = [第一页, 第一页]
    with pytest.raises(OSError, match="分页"):
        盘.列举()
    桶.list.side_effect = [(None, False, 回执(401))]
    with pytest.raises(OSError):
        盘.列举()


def test_同一空间复制成功才能删除(SDK):
    _, 桶, _, _ = SDK
    盘 = 创建盘()
    桶.copy.return_value = None
    with pytest.raises(OSError):
        盘.移动("a", "b")
    桶.copy.return_value = None, 回执(614)
    with pytest.raises(OSError):
        盘.移动("a", "b")
    桶.delete.assert_not_called()
    桶.copy.return_value = None, 回执()
    assert 盘.移动("a", "b")
    桶.copy.assert_called_with("sample", "项目/a", "sample", "项目/b", force="true")
    桶.delete.assert_called_once_with("sample", "项目/a")
    with pytest.raises(PermissionError):
        创建盘(只读=True).移动("a", "b")


def test_缺依赖有安装提示(monkeypatch):
    monkeypatch.setitem(sys.modules, "qiniu", None)
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[qiniu\]"):
        创建盘()


def test_大文件用分片上传(SDK, tmp_path, monkeypatch):
    _, _, 普通, _ = SDK
    分片 = Mock()
    monkeypatch.setattr(
        sys.modules["qiniu.services.storage.uploaders"], "ResumeUploaderV2", 分片, raising=False
    )
    分片.return_value.upload.return_value = {"key": "项目/视频.mp4"}, 回执()
    文件 = tmp_path / "视频.mp4"
    with 文件.open("wb") as 输出:
        输出.truncate(10 * 1024**2)
    assert 创建盘().上传文件(文件, "视频.mp4")
    普通.upload.assert_not_called()
    参数 = 分片.return_value.upload.call_args.kwargs
    assert 参数["key"] == "项目/视频.mp4"
    assert 参数["data_size"] == 文件.stat().st_size
    assert 参数["data"].closed
    assert 分片.call_args.kwargs["preferred_scheme"] == "https"
