"""用可控的 S3 响应核对前缀、分页、错误语义和只读访问。"""

import sys
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pyefun import efcFile
from pyefun.文件存储 import S3文件存储, 文件存储管理器


class 服务错误(Exception):
    def __init__(self, 代码):
        self.response = {"Error": {"Code": 代码}}


@pytest.fixture
def SDK(monkeypatch):
    驱动 = Mock()
    配置 = Mock()
    monkeypatch.setitem(sys.modules, "boto3", 驱动)
    monkeypatch.setitem(sys.modules, "botocore.config", SimpleNamespace(Config=配置))
    monkeypatch.setitem(sys.modules, "botocore.exceptions", SimpleNamespace(ClientError=服务错误))
    客户端 = 驱动.client.return_value
    客户端.copy_object.return_value = {"CopyObjectResult": {"ETag": "ok"}}
    客户端.put_object.return_value = {"ETag": "ok"}
    客户端.get_object.return_value = {"Body": BytesIO(b"ok"), "ContentLength": 2}
    客户端.head_object.return_value = {"ContentLength": 2, "ContentType": "text/plain"}
    客户端.delete_object.return_value = {}
    return 驱动, 配置, 客户端


def 创建盘(**选项):
    return S3文件存储("id", "secret", "https://example.invalid", "sample", "项目", **选项)


def test_英文构造参数兼容和路径模式(SDK):
    驱动, 配置, 客户端 = SDK
    盘 = efcFile.S3FileStorage(
        access_key="id",
        secret_key="secret",
        endpoint_url="https://example.invalid",
        region_name="auto",
        bucket_name="sample",
        path_prefix="项目/",
        use_path_style=True,
        session_token="temporary",
    )
    assert 盘.s3_client is 客户端
    assert 驱动.client.call_args.kwargs["region_name"] == "auto"
    assert 驱动.client.call_args.kwargs["aws_session_token"] == "temporary"
    assert 配置.call_args.kwargs["s3"]["addressing_style"] == "path"
    assert 盘.put("报告.txt", b"ok")
    客户端.put_object.assert_called_once_with(
        Bucket="sample", Key="项目/报告.txt", Body=b"ok", ContentType="text/plain"
    )
    assert 盘.get("报告.txt") == b"ok"
    assert 客户端.get_object.return_value["Body"].closed
    assert 盘.size("报告.txt") == 2 and 盘.mime_type("报告.txt") == "text/plain"
    客户端.head_object.assert_called_with(Bucket="sample", Key="项目/报告.txt")


def test_管理器可为只读云盘生成五分钟下载地址(SDK):
    _, 配置, 客户端 = SDK
    管理 = 文件存储管理器("s3").注册("s3", 创建盘(只读=True))
    客户端.generate_presigned_url.return_value = "https://example.invalid/link"
    assert 管理.取临时链接(路径="报告 #1") == 客户端.generate_presigned_url.return_value
    assert 配置.call_args.kwargs["signature_version"] == "s3v4"
    客户端.generate_presigned_url.assert_called_once_with(
        "get_object", Params={"Bucket": "sample", "Key": "项目/报告 #1"}, ExpiresIn=300
    )
    客户端.get_object.assert_not_called()


def test_临时链接先检查路径和有效秒数(SDK):
    盘 = 创建盘()
    for 数值 in (0, -1, 604801, True, 0.5, "60"):
        with pytest.raises(ValueError):
            盘.取临时链接("a", 数值)
    for 键 in ("", "../旧", "/绝对", "a//b"):
        with pytest.raises(ValueError):
            盘.取临时链接(键)
    SDK[-1].generate_presigned_url.assert_not_called()


def test_重名不发请求且分块下载失败保留原件(SDK, tmp_path):
    class 分块流(BytesIO):
        def read(self, size=-1):
            assert 0 < size <= 1024**2
            return super().read(1)

    _, _, 客户端 = SDK
    盘 = 创建盘(只读=True)
    目标 = tmp_path / "a"
    目标.write_bytes(b"old")
    with pytest.raises(FileExistsError):
        盘.下载文件("a", 目标)
    客户端.get_object.assert_not_called()
    for 长度 in (1, 3):
        流 = 分块流(b"ok")
        客户端.get_object.return_value = {"Body": 流, "ContentLength": 长度}
        with pytest.raises(OSError, match="长度"):
            盘.下载文件("a", 目标, 覆盖=True)
        assert 流.closed and 目标.read_bytes() == b"old"
        assert list(tmp_path.iterdir()) == [目标]


def test_分页时过滤标记和前缀外对象(SDK):
    _, _, 客户端 = SDK
    分页 = 客户端.get_paginator.return_value
    分页.paginate.return_value = [
        {"Contents": [{"Key": "项目/a/b"}, {"Key": "项目/a/"}]},
        {},
        {"Contents": [{"Key": "另一盘/a/x"}, {"Key": "项目/a/a"}]},
    ]
    assert 创建盘().列举("a/") == ["a/a", "a/b"]
    客户端.get_paginator.assert_called_once_with("list_objects_v2")
    分页.paginate.assert_called_once_with(Bucket="sample", Prefix="项目/a/")


def test_复制的两端都带前缀且失败不删除(SDK):
    _, _, 客户端 = SDK
    盘 = 创建盘()
    for 响应 in ({}, {"CopyObjectResult": {}}, {"Error": {"Code": "AccessDenied"}}):
        客户端.copy_object.return_value = 响应
        with pytest.raises(OSError):
            盘.移动("a", "b")
    客户端.copy_object.side_effect = 服务错误("AccessDenied")
    with pytest.raises(服务错误):
        盘.移动("a", "b")
    客户端.delete_object.assert_not_called()
    客户端.copy_object.side_effect = None
    客户端.copy_object.return_value = {"CopyObjectResult": {"ETag": "ok"}}
    assert 盘.移动("a", "b")
    客户端.copy_object.assert_called_with(
        Bucket="sample", Key="项目/b", CopySource={"Bucket": "sample", "Key": "项目/a"}
    )
    客户端.delete_object.assert_called_once_with(Bucket="sample", Key="项目/a")


def test_只读盘可区分不存在拒绝访问和未读完(SDK):
    _, _, 客户端 = SDK
    盘 = 创建盘(只读=True)
    for 代码 in ("404", "NoSuchKey", "NotFound"):
        客户端.head_object.side_effect = 服务错误(代码)
        assert not 盘.存在("a")
    for 代码 in ("403", "AccessDenied", "NoSuchBucket"):
        客户端.head_object.side_effect = 服务错误(代码)
        with pytest.raises(服务错误):
            盘.存在("a")
    客户端.get_object.return_value["ContentLength"] = 3
    with pytest.raises(OSError):
        盘.读取("a")
    assert 客户端.get_object.return_value["Body"].closed
    with pytest.raises(PermissionError):
        盘.移动("a", "b")
    客户端.copy_object.assert_not_called()


def test_凭据和依赖均按需检查(monkeypatch):
    monkeypatch.setitem(sys.modules, "boto3", None)
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[s3\]"):
        创建盘()
    with pytest.raises(ValueError):
        S3文件存储("", "secret", "https://example.invalid", "sample")
