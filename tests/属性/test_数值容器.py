"""把整数精度、排序稳定性、原地更新和随机序列等历史约定写成可执行性质。"""

import math
import random
import sys

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from pyefun.核心支持库 import 数组操作 as 容器
from pyefun.核心支持库 import 算数运算 as 数学
from pyefun.核心支持库.类型转换 import 到整数
from pyefun.核心易函数支持库.实用函数 import 数组_随机排序


@given(st.integers(-(2**2048), 2**2048))
@example(2**53 + 1)
@example(-(2**53 + 1))
@example(10**400)
def test_整数和十进制整数文本往返不经过浮点数(数):
    """9fa6ab1 修复到整数的精度。两个入口都应支持带符号和空白的整数文本。"""
    文本 = f"  {数:+d}\n"
    assert 数学.取整数(val=数) == 数学.取整数(val=文本) == 数
    assert 到整数(数) == 到整数(文本) == 到整数(文本.encode()) == 数
    assert 数学.取整(文本) == 数


@given(st.integers(0, 10**60))
@example(2**53 + 1)
@example(0)
def test_超限整数保留解释器异常而非舍入或溢出(整数):
    """前导零计入位数，符号、空白和下划线不计入。"""
    上限 = sys.get_int_max_str_digits()
    if not 0 < 上限 <= 100_000:
        pytest.skip("当前进程未限制十进制位数或上限过大")
    边界 = str(整数).zfill(上限)
    for 转换 in (数学.取整数, 到整数):
        assert 转换(f" -0_{边界[1:]}\n") == -整数
        with pytest.raises(ValueError):
            转换(f"　-０_{边界}　")
        for 文本 in ("0" + 边界, f"\t+0_{边界} ", f" -0_{边界}\n", "9" * (上限 + 1)):
            for 输入 in (文本, 文本.encode()):
                with pytest.raises(ValueError) as 原异常:
                    int(输入)
                with pytest.raises(ValueError) as 实际异常:
                    转换(输入)
                assert 实际异常.value.args == 原异常.value.args


def test_长浮点文本仍按浮点数规则截断或报错():
    填充 = "0" * sys.int_info.str_digits_check_threshold
    for 转换 in (数学.取整数, 到整数):
        for 文本 in (填充 + "123.75", 填充 + "12375e-2"):
            assert 转换(文本) == 转换(文本.encode()) == 123
        with pytest.raises(OverflowError):
            转换(" " * len(填充) + "-inf")
        with pytest.raises(ValueError):
            转换(b" " * len(填充) + b"NaN")


@given(st.floats(allow_nan=False, allow_infinity=False))
@example(-8852791.5123456789)
@example(8852791.5)
@example(-0.0)
def test_小数与科学计数法按浮点值向零截断(数):
    """30a1c03、fb5bb12 要求支持正负小数文本，保留与 float 相同的精度。"""
    整数 = math.trunc(数)
    assert 数学.取整(数) == 数学.取整数(数) == 到整数(数) == 整数
    for 文本 in (repr(数), f"{数:+.17e}"):
        assert 数学.取整数(文本) == 到整数(文本) == 到整数(文本.encode()) == 整数
    assert 数学.向下取整(数) <= 数 <= 数学.向上取整(数)
    assert 0 <= 数学.向上取整(数) - 数学.向下取整(数) <= 1


@pytest.mark.parametrize(
    "无效值,异常",
    [
        ("", ValueError),
        ("1.2x", ValueError),
        ("---1", ValueError),
        (float("nan"), ValueError),
        ("NaN", ValueError),
        (float("inf"), OverflowError),
        ("-inf", OverflowError),
        ("1e999", OverflowError),
        (None, TypeError),
    ],
)
def test_无效输入不得返回零或截取部分数字(无效值, 异常):
    """4b49c3a 回退了遇非数字就停止以及截到 32 位范围的旧实现。"""
    for 转换 in (数学.取整数, 到整数):
        with pytest.raises(异常):
            转换(无效值)


@given(st.integers(-(2**48), 2**48))
@example(-1)
def test_恰在整数中点时选偶数(整数):
    """限制数值范围使半个单位可由二进制浮点数精确表示。"""
    值 = 整数 + 0.5
    结果 = 整数 + 整数 % 2
    assert 数学.四舍五入(值, 0) == 结果
    assert 数学.保留位数(值, 0) == ("-0" if 整数 == -1 else str(结果))
    assert 数学.保留位数(值) == f"{值:.2f}"


@given(
    st.integers(),
    st.integers(-5000, 5000),
    st.one_of(st.integers(-100, -1), st.integers(1, 100)),
)
@example(8, 0, -1)
@example(0, 10, 3)
@example(10**100, -(10**100), -(10**99) + 1)
def test_range两端的最值与逐项比较一致(起点, 跨度, 步长):
    """覆盖正负步长、空区间、不能整除的跨度和超出机器整数范围的端点。"""
    区间 = range(起点, 起点 + 跨度, 步长)
    for 取值, 参考 in ((数学.取最小数, min), (数学.取最大数, max)):
        if 区间:
            assert 取值(区间) == 参考(iter(区间))
        else:
            with pytest.raises(ValueError):
                取值(区间)


@given(st.lists(st.integers(), max_size=80), st.integers(-200, 200), st.integers())
def test_插入再弹出还原成员并保持输入独立(成员, 下标, 新增):
    """按 Python 插入时的索引截断规则推算真实位置。"""
    原样 = 成员.copy()
    包装 = 容器.数组(data=成员)
    内部 = 包装.取所有成员()
    assert 内部 is not 成员
    位置 = max(0, len(成员) + 下标) if 下标 < 0 else min(下标, len(成员))
    包装.插入成员(object=新增, index=下标)
    assert 内部 == 原样[:位置] + [新增] + 原样[位置:]
    assert 包装.统计成员次数(新增) == 原样.count(新增) + 1
    assert 包装.弹出成员(index=位置) == 新增
    包装.翻转()
    assert 内部 == 原样[::-1]
    包装.翻转()
    包装.清空()
    assert 包装.取所有成员() == []
    assert 成员 == 内部 == 原样


@given(st.lists(st.integers(-5, 5), max_size=100), st.booleans(), st.sampled_from([0, -2]))
@example([1, 0, 1], True, 0)
def test_排序只看指定子成员且同键保持先后次序(键, 降序, 下标):
    """bedd663 与 c72ade2 引入元组、列表子成员排序。相同主键不能比较其余字段。"""
    行 = [([值, i] if i % 2 else (值, i)) for i, 值 in enumerate(键)]
    数组 = 容器.数组(行)
    内部 = 数组.取所有成员()
    (数组.从大到小 if 降序 else 数组.从小到大)(下标=下标)
    assert 内部 is 数组.取所有成员()
    预期索引 = [i for 值 in sorted(set(键), reverse=降序) for i, x in enumerate(键) if x == 值]
    assert [元素[1] for 元素 in 内部] == 预期索引
    assert [元素[1] for 元素 in 行] == list(range(len(键)))
    升序 = 容器.数组_按子成员大小排序(iter(行), 成员索引=下标)
    assert 升序 == sorted(行, key=lambda x: x[0])


@given(st.lists(st.integers(-50, 50), min_size=1, max_size=100))
def test_标量和子序列可以混用(值):
    """首项的类型不能决定后续项的取键方式。"""
    数组 = 容器.数组(项 if i % 2 == 0 else [i, 项] for i, 项 in enumerate(值))
    数组.从小到大(下标=1)
    结果 = [项 if isinstance(项, int) else 项[1] for 项 in 数组.取所有成员()]
    assert 结果 == sorted(值)
    assert 结果[0] == 数学.取最小数(iter(值))
    assert 结果[-1] == 数学.取最大数(iter(值))


@given(st.lists(st.text(max_size=12), max_size=40))
def test_字符串按完整内容比较和按长度稳定排序(文本):
    数组 = 容器.数组(文本)
    数组.从大到小()
    assert 数组.取所有成员() == sorted(文本, reverse=True)
    结果 = 容器.数组_按成员长度排序(iter(文本))
    assert 结果 == [
        词 for 长度 in sorted(set(map(len, 文本)), reverse=True) for 词 in 文本 if len(词) == 长度
    ]


@given(st.lists(st.integers(-4, 4), max_size=50), st.lists(st.text(max_size=5), max_size=50))
@example([2, 1, 2], ["甲", "乙", "丙", "忽略"])
def test_字典往返保留首次插入顺序和最后一次取值(键, 值):
    """09f5acb 的键值合并取较短长度，单个记录多余的列不参与转换。"""
    组合 = 容器.列表_合并为字典(iter(键), iter(值))
    配对 = list(zip(键, 值))
    assert 组合 == 容器.列表_转字典((k, v, None) for k, v in 配对)
    assert 容器.字典_取全部键(组合) == list(dict.fromkeys(键[: len(值)]))
    assert 容器.字典_取全部值(组合) == [next(v for k, v in reversed(配对) if k == x) for x in 组合]
    assert 容器.列表_转字典(容器.字典_转列表(组合)) == 组合


@given(st.dictionaries(st.integers(), st.lists(st.integers(), max_size=4), max_size=16))
def test_覆盖式浅拷贝保留目标身份和内部引用(原):
    """c72ade2 修复仅重绑局部变量的问题。自拷贝不能先清空。"""
    新 = {"旧": None}
    引用 = 新
    assert 容器.字典_拷贝(新字典=新, 原字典=原)
    assert list(引用) == list(原)
    assert all(引用[k] is v for k, v in 原.items())
    assert 容器.字典_拷贝(新, 新) and 新 == 原
    新["变更"] = []
    assert "变更" not in 原


@given(
    st.one_of(st.integers(), st.text(max_size=8), st.binary(max_size=8)),
    st.integers(-50, 50),
    st.integers(1, 80),
)
@example(0, 1, 1)
def test_同种子同调用顺序可重放且抽样不替换(种子, 起点, 数量):
    """07af58c、c72ade2 使用模块随机源，明确验证种子和闭区间。"""
    原状态 = random.getstate()
    try:
        数学.置随机数种子(欲置入的种子数值=种子)
        参考 = random.Random(种子)
        终点 = 起点 + 数量 - 1
        assert 数学.取随机数(起点, 终点) == 参考.randint(起点, 终点)
        样本 = list(range(起点, 终点 + 1))
        assert 容器.数组_取随机成员(样本) == 参考.choice(样本)
        抽样 = 容器.数组_取随机成员数组(样本, 数量)
        assert 抽样 == 参考.sample(样本, 数量)
        assert sorted(抽样) == 样本
        # 2772c70 纠正了数组_随机排序的调用，重复项也要原地保留。
        打乱 = 样本 * 2
        预期 = 打乱.copy()
        参考.shuffle(预期)
        assert 数组_随机排序(打乱) is None
        assert 打乱 == 预期
        with pytest.raises(ValueError):
            容器.数组_取随机成员数组(样本, 数量 + 1)
    finally:
        random.setstate(原状态)


@pytest.mark.parametrize("列", [tuple, list])
def test_同类行排序保留原对象与重复项顺序(列):
    行 = [列((i, i % 7)) for i in range(100)]
    for 倒序 in (True, False):
        包装 = 容器.数组(行)
        内部 = 包装.取所有成员()
        (包装.从大到小 if 倒序 else 包装.从小到大)(下标=-1)
        assert 内部 is 包装.取所有成员()
        预期 = sorted(行, key=lambda 项: 项[-1], reverse=倒序)
        assert all(甲 is 乙 for 甲, 乙 in zip(内部, 预期, strict=True))
        with pytest.raises(IndexError):
            包装.从小到大(下标=2)
        assert 内部 == 预期


def test_排序检查末项与自定义子类():
    class 行(list):
        def __getitem__(self, 键):
            return -super().__getitem__(键)

    for 末项 in ([50, -1], (50, -1), 行([50, 1])):
        包装 = 容器.数组([*range(128), 末项])
        包装.从小到大(下标=1)
        assert 包装.取所有成员() == [末项, *range(128)]

    class 自定义(容器.数组):
        def 排序(self, **选项):
            assert 选项["key"]([1, 0]) == 0
            super().排序(**选项)

    包装 = 自定义(range(20))
    包装.从大到小(下标=1)
    assert 包装.取所有成员() == list(range(19, -1, -1))
