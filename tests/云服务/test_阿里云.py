"""使用内存替身验证参数传递。测试不读取配置、不创建真实 SDK 客户端。"""

import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import pyefun.阿里云SDK as 云服务


class _函数客户端:
    def __init__(self, **kwargs):
        self.配置 = kwargs
        self.invoke_function = Mock()
        self.list_services = Mock()
        self.list_functions = Mock()
        self.do_http_request = Mock()


class _授权:
    def __init__(self, *args):
        self.参数 = args


class _存储桶:
    def __init__(self, *args, **kwargs):
        self.参数 = args
        self.配置 = kwargs
        self.put_object = Mock()
        self.get_object = Mock()
        self.delete_object = Mock()
        self.put_object_from_file = Mock()
        self.get_object_to_file = Mock()


@pytest.fixture(autouse=True)
def 隔离SDK(monkeypatch):
    """在加载适配器之前替换供应商模块，测试结束后恢复原模块缓存。"""
    模块名 = [f"{云服务.__name__}.{名称}" for 名称 in ("fc", "fc.fc", "oss", "oss.oss")]
    for 名称 in 模块名:
        monkeypatch.delitem(sys.modules, 名称, raising=False)
    for 子包 in ("fc", "oss"):
        monkeypatch.delattr(云服务, 子包, raising=False)
    monkeypatch.setitem(sys.modules, "fc2", SimpleNamespace(Client=_函数客户端))
    monkeypatch.setitem(
        sys.modules, "oss2", SimpleNamespace(Auth=_授权, Bucket=_存储桶, ObjectIterator=Mock())
    )
    yield
    for 名称 in 模块名:
        sys.modules.pop(名称, None)
    for 子包 in ("fc", "oss"):
        vars(云服务).pop(子包, None)


def test_缺依赖时不阻碍导入(monkeypatch):
    monkeypatch.setitem(sys.modules, "fc2", None)
    monkeypatch.setitem(sys.modules, "oss2", None)
    from pyefun.阿里云SDK import fc, oss

    assert "pyefun.阿里云SDK.fc.fc" not in sys.modules
    assert "pyefun.阿里云SDK.oss.oss" not in sys.modules
    for 子包 in (fc, oss):
        with pytest.raises(AttributeError):
            getattr(子包, "不存在的接口")
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[cloud\]"):
        fc.阿里云函数计算("", "", "")
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[cloud\]"):
        oss.获取授权("", "")
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[cloud\]"):
        oss.初始化Bucket(None, "", "")


@pytest.mark.parametrize("子包,依赖", [("fc", "fc2"), ("oss", "oss2")])
def test_供应商内部导入错误应透传(monkeypatch, 子包, 依赖):
    def 导入(name):
        assert name == 依赖
        raise ModuleNotFoundError("missing_inner_package", name="missing_inner_package")

    monkeypatch.setattr(云服务, "import_module", 导入)
    with pytest.raises(ModuleNotFoundError, match="missing_inner_package"):
        import_module(f"pyefun.阿里云SDK.{子包}.{子包}")


@pytest.fixture
def 客户端():
    from pyefun.阿里云SDK.fc import 阿里云函数计算
    from pyefun.阿里云SDK.fc.fc import 阿里云函数计算 as 旧入口

    assert 阿里云函数计算 is 旧入口
    return 阿里云函数计算("example.invalid", "id", "dummy", Timeout=120)


def test_异步调用与普通调用相互独立(客户端):
    assert isinstance(客户端, _函数客户端)
    assert 客户端.配置 == dict(
        endpoint="example.invalid", accessKeyID="id", accessKeySecret="dummy", Timeout=120
    )
    结果 = 客户端.调用事件函数("服务", "函数", b"data", 异步调用=True)
    assert 结果 is 客户端.invoke_function.return_value
    客户端.invoke_function.assert_called_once_with(
        "服务", "函数", b"data", headers={"x-fc-invocation-type": "Async"}, qualifier=None
    )
    客户端.调用事件函数("服务", "函数")
    客户端.invoke_function.assert_called_with("服务", "函数", None, headers={}, qualifier=None)


def test_异步标志不修改调用方请求头(客户端):
    原请求头 = {"X-Fc-Invocation-Type": "Sync", "Accept": "text/plain"}
    客户端.调用事件函数(
        "服务", "函数", 参数=b"body", headers=原请求头, qualifier="v2", 异步调用=True
    )
    客户端.invoke_function.assert_called_once_with(
        "服务",
        "函数",
        b"body",
        headers={"Accept": "text/plain", "x-fc-invocation-type": "Async"},
        qualifier="v2",
    )
    assert 原请求头 == {"X-Fc-Invocation-Type": "Sync", "Accept": "text/plain"}


def test_服务与函数分页参数(客户端):
    分页 = dict(limit=3, nextToken="next", prefix="pre", startKey="start", headers={"X-Test": "a"})
    标签 = {"example": "test"}
    assert 客户端.列出服务(**分页, tags=标签) is 客户端.list_services.return_value
    客户端.list_services.assert_called_once_with(**分页, tags=标签)
    assert 客户端.列出函数("服务", **分页, qualifier="v2") is 客户端.list_functions.return_value
    客户端.list_functions.assert_called_once_with(serviceName="服务", **分页, qualifier="v2")
    assert 客户端.list_functions.call_args.kwargs["headers"] is not 分页["headers"]
    assert 客户端.list_services.call_args.kwargs["headers"] is not 分页["headers"]


def test_HTTP参数和错误透传(客户端):
    参数 = dict(headers={"Accept": "text/plain"}, params={"x": "1"}, body=b"data")
    assert (
        客户端.调用http函数("POST", "服务", "函数", "/test", **参数)
        is 客户端.do_http_request.return_value
    )
    客户端.do_http_request.assert_called_once_with("POST", "服务", "函数", "/test", **参数)
    assert 客户端.do_http_request.call_args.kwargs["headers"] is not 参数["headers"]
    客户端.do_http_request.side_effect = TimeoutError("超时")
    with pytest.raises(TimeoutError):
        客户端.调用http函数("GET", "服务", "函数", "/")


@pytest.fixture
def 桶():
    from pyefun.阿里云SDK.oss import 初始化Bucket, 获取授权
    from pyefun.阿里云SDK.oss.oss import 初始化Bucket as 旧入口

    assert 初始化Bucket is 旧入口
    授权 = 获取授权("id", "dummy")
    assert 授权.参数 == ("id", "dummy")
    return 初始化Bucket(授权, "example.invalid", "demo", connect_timeout=10, app_name="app")


def test_存储桶初始化(桶):
    assert isinstance(桶, _存储桶)
    assert isinstance(桶.参数[0], _授权)
    assert 桶.参数[1:] == ("example.invalid", "demo")
    assert 桶.配置 == dict(
        is_cname=False, session=None, connect_timeout=10, app_name="app", enable_crc=True
    )


def test_上传两种来源(桶):
    参数 = dict(headers={"Content-Type": "text/plain"}, progress_callback=Mock())
    assert 桶.上传文件("key", b"text", **参数) is 桶.put_object.return_value
    桶.put_object.assert_called_once_with("key", b"text", **参数)
    assert 桶.上传文件从文件路径("key", "demo.txt", **参数) is 桶.put_object_from_file.return_value
    桶.put_object_from_file.assert_called_once_with("key", "demo.txt", **参数)


def test_读取与下载(桶, tmp_path):
    参数 = dict(
        byte_range=(0, 5),
        headers={"Accept": "text/plain"},
        progress_callback=Mock(),
        process="demo",
        params={"versionId": "1"},
    )
    assert 桶.获取文件("key", **参数) is 桶.get_object.return_value
    桶.get_object.assert_called_once_with("key", **参数)
    目标 = tmp_path / "demo.txt"
    目标.write_bytes(b"old")

    def 下载(key, filename, **kwargs):
        assert key == "key" and kwargs == 参数
        Path(filename).write_bytes(b"abcdef")
        return 桶.get_object_to_file.return_value

    桶.get_object_to_file.side_effect = 下载
    assert 桶.下载文件("key", str(目标), **参数) is 桶.get_object_to_file.return_value
    assert 目标.read_bytes() == b"abcdef"
    assert list(tmp_path.iterdir()) == [目标]


def test_对象不存在时保留旧文件(桶, tmp_path):
    目标 = tmp_path / "已有.txt"
    目标.write_bytes(b"old")

    def 下载(key, filename, **kwargs):
        Path(filename).write_bytes(b"")
        raise FileNotFoundError(key)

    桶.get_object_to_file.side_effect = 下载
    with pytest.raises(FileNotFoundError):
        桶.下载文件("missing", str(目标))
    assert 目标.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [目标]


def test_删除保留版本与请求头(桶):
    参数 = dict(params={"versionId": "abc"}, headers={"If-Match": "etag"})
    assert 桶.删除文件("key", **参数) is 桶.delete_object.return_value
    桶.delete_object.assert_called_once_with("key", **参数)


@pytest.mark.parametrize(("上限", "页长"), [(1, 1), (13, 13), (1001, 1000)])
def test_列举结果总量不固定为十个(桶, 上限, 页长):
    迭代器 = sys.modules["oss2"].ObjectIterator
    对象 = iter(SimpleNamespace(key=f"test/{i}") for i in range(上限 + 1))
    迭代器.return_value = 对象
    参数 = dict(delimiter="/", marker="after", max_retries=2, headers={"X-Test": "1"})
    assert 桶.列举文件(前缀="test/", max_keys=上限, **参数) == [f"test/{i}" for i in range(上限)]
    迭代器.assert_called_once_with(桶, prefix="test/", max_keys=页长, **参数)
    assert next(对象).key == f"test/{上限}"


def test_无效上限不发起请求(桶):
    assert 桶.列举文件(max_keys=0) == []
    with pytest.raises(ValueError, match="max_keys"):
        桶.列举文件(max_keys=-1)
    sys.modules["oss2"].ObjectIterator.assert_not_called()


def test_列举少于上限时直接结束(桶):
    迭代器 = sys.modules["oss2"].ObjectIterator
    迭代器.return_value = iter([SimpleNamespace(key="a")])
    assert 桶.列举文件() == ["a"]
    迭代器.assert_called_once_with(
        桶, prefix="", delimiter="", marker="", max_keys=100, max_retries=None, headers=None
    )
