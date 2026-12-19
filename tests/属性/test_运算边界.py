"""校验容器原地更新、数学函数的定义域和转换失败的返回约定。"""

import math
from unittest.mock import patch

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from pyefun.核心支持库 import 公用函数
from pyefun.核心支持库 import 数组操作 as 容器
from pyefun.核心支持库 import 算数运算 as 数学
from pyefun.核心支持库 import 类型转换 as 转换
from pyefun.核心支持库 import 编码转换 as 进制


@given(st.lists(st.integers(-3, 3), min_size=1), st.sampled_from([None, False, 0, ""]))
@example([1, 2, 1], False)
def test_字典区分缺失和已有假值且保留写入顺序(键, 假值):
    共享 = []
    表 = 容器.字典_生成(iter(键), 共享)
    assert list(表) == list(dict.fromkeys(键))
    assert all(值 is 共享 for 值 in 表.values())
    缺失 = object()
    assert 容器.字典_取指定键值(表, None, 缺失) is 缺失
    assert 容器.字典_取值添加(表, None, 假值) is 假值
    assert 容器.字典_取值添加(表, None, 缺失) is 假值
    assert 容器.字典_取指定键值(表, None, 缺失) is 假值
    assert 容器.字典_取值并删除(表, None, 缺失) is 假值
    assert 容器.字典_取值并删除(表, None, 缺失) is 缺失
    assert 容器.字典_取值并删除(表, 键[0]) is 共享
    assert 容器.字典_取值添加(表, 键[0], 共享) is 共享
    assert 容器.字典_取出并删除最后键值(表) == (键[0], 共享)
    assert 容器.字典_清空(表) is True and not 表
    with pytest.raises(KeyError):
        容器.字典_取出并删除最后键值(表)


@given(st.lists(st.integers(-3, 3)), st.integers(-3, 3), st.booleans())
@example([1, 2, 1], 1, False)
def test_两种列表接口原地移除首个匹配成员(原, 值, 降序):
    包装 = 容器.数组(原)
    内部 = 包装.取所有成员()
    列表 = 原.copy()
    包装.加入成员(值)
    assert 容器.列表_加入成员(列表, 值) is True
    首项 = (原 + [值]).index(值)
    assert 包装.查找成员(值) == 容器.列表_查找成员位置(列表, 值) == 首项
    assert 容器.列表_取出现次数(列表, 值) == 原.count(值) + 1
    包装.移除成员(值)
    assert 容器.列表_删除指定值(列表, 值) is True
    assert 列表 == 内部 == 原[:首项] + (原 + [值])[首项 + 1 :]
    assert 容器.列表_插入成员(列表, 0, 值) is True
    assert 容器.列表_取值并删除(列表, 0) == 值
    assert 容器.列表_合并列表(列表, iter(原)) is True
    assert 容器.列表_倒序排列(列表) is True and 列表 == (内部 + 原)[::-1]
    assert 容器.列表_大小排序(列表, 降序) is True
    排序结果 = sorted(内部 + 原, reverse=降序)
    assert 列表 == 排序结果
    with pytest.raises(ValueError):
        容器.列表_删除指定值(列表, 4)
    with pytest.raises(IndexError):
        容器.列表_取值并删除(列表, len(列表))
    assert 列表 == 排序结果
    if 排序结果:
        assert 容器.列表_取值并删除(列表) == 排序结果[-1]
        assert 列表 == 排序结果[:-1]


@given(st.floats(-1.5, 1.5), st.integers(-(2**26), 2**26))
@example(0.0, -1)
def test_反正切取主值且平方的算术平方根非负(角, 整数):
    """角限于主值区间，整数平方保证在浮点数的精确表示范围内。"""
    正弦, 余弦 = 数学.求正弦(角), 数学.求余弦(角)
    assert 正弦**2 + 余弦**2 == pytest.approx(1, abs=1e-14)
    assert 数学.求正切(角) == pytest.approx(正弦 / 余弦, abs=1e-13)
    assert 数学.求反正切(数学.求正切(角 + math.pi)) == pytest.approx(角, abs=1e-14)
    assert 数学.求平方根(数学.求次方(整数, 2)) == 数学.取绝对值(整数) == abs(整数)
    with pytest.raises(ValueError):
        数学.求平方根(-1 - abs(整数))


@given(st.text(), st.floats(allow_infinity=False, allow_nan=False), st.integers(-86400, 86400))
@example("中文\r\n🌐", -0.0, -1)
def test_旧转换接口保持数字符号和文本编码约定(文本, 数, 秒):
    字节 = 转换.到字节集(文本)
    assert 转换.到文本(memoryview(字节)) == 文本
    with pytest.raises(UnicodeDecodeError):
        转换.到文本(字节 + b"\xff")
    assert 转换.到数值(repr(数).encode()).hex() == 数.hex()
    assert 转换.到时间(秒).取时间戳() == 秒
    数据 = {"内容": [文本, 数]}
    结果 = 转换.json到文本(数据)
    assert 结果.isascii() and 转换.json解析(bytearray(结果, "ascii")) == 数据


@given(st.integers(-(2**2048), 2**2048))
@example(0)
@example(-1)
def test_进制往返保留符号且零与转换失败可区分(数):
    for 格式化, 解析, 前缀, 非法数字 in (
        (进制.进制_十到二, 进制.进制_二到十, "0b", "2"),
        (进制.进制_十到八, 进制.进制_八到十, "0o", "8"),
        (进制.进制_十到十六, 进制.进制_十六到十, "0x", "g"),
    ):
        文本 = 格式化(数)
        assert 文本.startswith(("-" if 数 < 0 else "") + 前缀)
        for 输入 in (文本, 文本.upper(), 文本.replace(前缀, "")):
            结果 = 解析(输入)
            assert type(结果) is int and 结果 == 数
        with patch.object(公用函数, "异常显示信息", 0):
            assert 解析(文本 + 非法数字) is False
            assert 格式化(文本) is False
