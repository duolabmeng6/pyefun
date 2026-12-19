"""基于内存 SDK 替身核对异步头隔离、分页边界和删除参数。"""

from importlib.util import find_spec, module_from_spec
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

import pyefun.阿里云SDK as 云服务


def _加载适配器(名称, SDK):
    """以临时模块执行适配器，避免读取供应商配置和变更正常导入缓存。"""
    说明 = find_spec(f"pyefun.阿里云SDK.{名称}.{名称}")
    模块 = module_from_spec(说明)
    with patch.object(云服务, "_加载SDK", return_value=SDK):
        说明.loader.exec_module(模块)
    return 模块


class _内存客户端:
    def __init__(self, *args, **kwargs):
        pass


def _桶(列表):
    SDK = SimpleNamespace(Bucket=_内存客户端, Auth=_内存客户端, ObjectIterator=列表)
    适配器 = _加载适配器("oss", SDK)
    return 适配器.初始化Bucket(None, "离线", "示例")


请求头名 = "x-fc-invocation-type"
名称 = st.text(alphabet="abcxyz0123456789", min_size=1, max_size=12)
自定义头 = st.dictionaries(
    st.one_of(名称, st.sampled_from((请求头名, 请求头名.title(), 请求头名.upper()))),
    名称,
    max_size=6,
)


@given(自定义头, st.lists(st.booleans(), min_size=2, max_size=8))
@example({"X-Fc-Invocation-Type": "Sync", "x-fc-invocation-type": "Sync"}, [True, False])
@example({}, [True, False, True])
def test_函数计算共享请求头时同步和异步互不影响(请求头, 顺序):
    """即使 SDK 修改收到的请求头，调用者的字典与下一次请求也保持独立。"""
    SDK = SimpleNamespace(Client=_内存客户端)
    客户端 = _加载适配器("fc", SDK).阿里云函数计算("离线", "", "")
    初始 = 请求头.copy()
    客户端.invoke_function = Mock(side_effect=lambda *args, headers, **kw: headers)
    for 异步 in 顺序:
        实际 = 客户端.调用事件函数("示例", "计算", headers=请求头, 异步调用=异步)
        if 异步:
            assert [值 for 键, 值 in 实际.items() if 键.lower() == 请求头名] == ["Async"]
            assert {键: 值 for 键, 值 in 实际.items() if 键.lower() != 请求头名} == {
                键: 值 for 键, 值 in 初始.items() if 键.lower() != 请求头名
            }
        else:
            assert 实际 == 初始
        实际.clear()
        实际["sdk"] = "temporary"
        assert 请求头 == 初始
    assert 客户端.调用事件函数("示例", "计算", 异步调用=True) == {请求头名: "Async"}
    assert 客户端.调用事件函数("示例", "计算") == {}


@given(st.integers(-4, 2200), st.integers(0, 2300), st.text(max_size=12))
@example(0, 5, "空")
@example(1001, 1003, "跨页")
@example(-1, 1, "负值")
def test_对象枚举上限不随分页或数据长度改变(上限, 可用数, 前缀):
    """SDK 仅控制页大小。独立计算总数量，验证适配器不会多消费一个对象。"""
    已访问 = []

    def 每页():
        for 序号 in range(可用数):
            已访问.append(序号)
            yield SimpleNamespace(key=f"{前缀}/{序号}")

    读取 = Mock(return_value=每页())
    桶 = _桶(读取)
    if 上限 < 0:
        with pytest.raises(ValueError):
            桶.列举文件(前缀=前缀, max_keys=上限)
        读取.assert_not_called()
        return
    文件列表 = 桶.列举文件(前缀=前缀, max_keys=上限)
    数量 = min(可用数, 上限)
    assert 已访问 == list(range(数量))
    assert 文件列表 == [f"{前缀}/{编号}" for 编号 in range(数量)]
    if 上限 == 0:
        读取.assert_not_called()
    else:
        assert 读取.call_args.kwargs["prefix"] == 前缀
        assert 读取.call_args.kwargs["max_keys"] == min(上限, 1000)


@given(st.text(min_size=1, max_size=32), 名称, 自定义头)
def test_版本化删除完整保留参数(键, 版本, 请求头):
    桶 = _桶(None)
    桶.delete_object = Mock()
    assert (
        桶.删除文件(键, params={"versionId": 版本}, headers=请求头.copy())
        is 桶.delete_object.return_value
    )
    桶.delete_object.assert_called_once_with(键, params={"versionId": 版本}, headers=请求头)
