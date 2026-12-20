"""只用模拟桶检查键、分页及失败处理。安装后的真实 SDK 由 check_选装.py 验证。"""

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pyefun import efcFile
from pyefun.文件存储 import OSS文件存储


class 缺少(Exception):
    pass


class 缺少桶(缺少):
    pass


@pytest.fixture
def SDK(monkeypatch):
    import pyefun.阿里云SDK as 云

    替身 = SimpleNamespace(
        ObjectIterator=Mock(), exceptions=SimpleNamespace(NoSuchBucket=缺少桶, NotFound=缺少)
    )
    包 = SimpleNamespace(获取授权=Mock(), 初始化Bucket=Mock())
    monkeypatch.setitem(sys.modules, "oss2", 替身)
    monkeypatch.setitem(sys.modules, "pyefun.阿里云SDK.oss", 包)
    monkeypatch.setattr(云, "oss", 包, raising=False)
    桶 = 包.初始化Bucket.return_value
    桶.bucket_name = "sample"
    桶.上传文件.return_value.status = 200
    桶.删除文件.return_value.status = 204
    桶.copy_object.return_value.status = 200
    桶.copy_object.return_value.resp.read.return_value = (
        b"<CopyObjectResult><ETag>x</ETag></CopyObjectResult>"
    )
    桶.获取文件.return_value.status = 200
    桶.获取文件.return_value.read.side_effect = [b"ok", b""]
    桶.获取文件.return_value.content_length = 2
    桶.head_object.return_value = SimpleNamespace(
        status=200, content_length=2, content_type="text/html"
    )
    return 替身, 包, 桶


def 创建盘(**选项):
    return OSS文件存储("id", "secret", "https://example.invalid", "sample", "项目甲", **选项)


def test_临时链接仅签名指定前缀下的下载(SDK):
    桶 = SDK[-1]
    盘 = 创建盘(只读=True)
    桶.sign_url.return_value = "https://example.invalid/link"
    assert 盘.取临时链接("目录/文 件#%.txt", 有效秒数=60) == 桶.sign_url.return_value
    桶.sign_url.assert_called_once_with("GET", "项目甲/目录/文 件#%.txt", 60, slash_safe=True)
    桶.获取文件.assert_not_called()


def test_前缀用于所有操作且列表可读回(SDK, capsys):
    替身, 包, 桶 = SDK
    盘 = 创建盘()
    包.初始化Bucket.assert_called_once_with(
        包.获取授权.return_value, "https://example.invalid", "sample"
    )
    assert 盘.写入("x.txt", b"ok")
    桶.上传文件.assert_called_once_with("项目甲/x.txt", b"ok")
    assert 盘.读取("x.txt") == b"ok"
    桶.获取文件.assert_called_once_with("项目甲/x.txt")
    桶.获取文件.return_value.close.assert_called_once()
    assert 盘.存在("x.txt")
    assert 盘.取大小("x.txt") == 2
    assert 盘.取MIME类型("x.txt") == "text/html"
    桶.head_object.assert_called_with("项目甲/x.txt")
    替身.ObjectIterator.return_value = [
        SimpleNamespace(key=键)
        for 键 in (
            "项目甲/文件/b",
            "项目甲/文件/a",
            "项目甲/文件/",
            "项目甲/目录/c",
            "项目甲/文件/../坏路径",
            "项目乙/文件/d",
        )
    ]
    assert 盘.列举("文件/") == ["文件/a", "文件/b"]
    替身.ObjectIterator.assert_called_once_with(桶, prefix="项目甲/文件/")
    assert 盘.移动("x.txt", "归档/x.txt")
    桶.copy_object.assert_called_once_with("sample", "项目甲/x.txt", "项目甲/归档/x.txt")
    桶.删除文件.assert_called_once_with("项目甲/x.txt")
    assert capsys.readouterr() == ("", "")


def test_复制未成功时不删除原文件(SDK, monkeypatch):
    _, _, 桶 = SDK
    盘 = 创建盘()
    桶.copy_object.return_value.status = 403
    with pytest.raises(OSError):
        盘.移动("a", "b")
    桶.copy_object.return_value.status = 200
    for 无效 in (b"<Error>failed</Error>", b"<CopyObjectResult>", b""):
        桶.copy_object.return_value.resp.read.return_value = 无效
        桶.copy_object.return_value.etag = None
        with pytest.raises(OSError):
            盘.移动("a", "b")
    桶.copy_object.side_effect = TimeoutError
    with pytest.raises(TimeoutError):
        盘.移动("a", "b")
    monkeypatch.setattr(盘, "copy", lambda *args: False)
    assert 盘.移动("a", "b") is False
    桶.删除文件.assert_not_called()


def test_空文件与传输故障有区别(SDK):
    _, _, 桶 = SDK
    盘 = 创建盘()
    对象 = 桶.获取文件.return_value
    对象.read.side_effect = None
    对象.read.return_value = b""
    with pytest.raises(OSError):
        盘.get("x")
    对象.close.assert_called_once()
    对象.content_length = 0
    assert 盘.get("x") == b""
    桶.head_object.side_effect = 缺少
    assert not 盘.exists("x")
    桶.head_object.side_effect = 缺少桶
    with pytest.raises(缺少桶):
        盘.exists("x")
    桶.head_object.side_effect = PermissionError
    with pytest.raises(PermissionError):
        盘.exists("x")
    桶.删除文件.return_value.status = 500
    with pytest.raises(OSError):
        盘.move("x", "y")


def test_英文关键字和只读盘(SDK):
    _, _, 桶 = SDK
    盘 = efcFile.OSSFileStorage(
        access_key="id",
        secret_key="secret",
        endpoint="https://example.invalid",
        bucket_name="sample",
        path_prefix="只读/",
        read_only=True,
    )
    assert 盘.get(key="a") == b"ok"
    桶.获取文件.assert_called_once_with("只读/a")
    with pytest.raises(PermissionError):
        盘.move("a", "b")
    桶.copy_object.assert_not_called()


def test_只接受完整的下载和已经完成的复制(SDK):
    _, _, 桶 = SDK
    盘 = 创建盘()
    桶.获取文件.return_value.status = 206
    with pytest.raises(OSError):
        盘.读取("x")
    桶.copy_object.return_value.status = 202
    with pytest.raises(OSError):
        盘.移动("x", "y")
    桶.删除文件.assert_not_called()


@pytest.mark.parametrize(
    "端点", ["", "ftp://server", "https://id:secret@storage.invalid", "host?token=key"]
)
def test_端点拒绝混入认证信息(端点):
    with pytest.raises(ValueError) as 错误:
        OSS文件存储("id", "secret", 端点, "sample")
    assert "secret" not in str(错误.value)


def test_非法配置先报错且不读取其他凭据(monkeypatch):
    monkeypatch.setitem(sys.modules, "oss2", None)
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[cloud\]"):
        创建盘()
    for 前缀 in ("../", "/外部", "目录//", "."):
        with pytest.raises(ValueError):
            OSS文件存储("id", "secret", "https://example.invalid", "sample", 前缀)
    with pytest.raises(ValueError):
        OSS文件存储("", "secret", "https://example.invalid", "sample")
