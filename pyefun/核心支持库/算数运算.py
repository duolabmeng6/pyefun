"""常用数学运算。三角函数统一使用弧度。"""

import math
import random
from collections.abc import Iterable

from .类型转换 import 到整数 as _到整数


def 四舍五入(欲被四舍五入的数值: float, 被舍入的位置: int) -> float:
    """按 Python round 舍入，正位数保留小数，负位数舍入整数部分。

    两个结果同样近时取偶数，例如 四舍五入(2.5, 0) 返回 2.0。

    Args:
        欲被四舍五入的数值: 要舍入的数，浮点数的实际值可能与写出的十进制数略有差异。
        被舍入的位置: 保留的小数位数。0 舍入到个位，-1 舍入到十位。

    Examples:
        from pyefun.基础 import 四舍五入

        assert 四舍五入(2.5, 0) == 2.0
        assert 四舍五入(3.5, 0) == 4.0
        assert 四舍五入(126, -1) == 130
    """
    return round(欲被四舍五入的数值, 被舍入的位置)


def 取绝对值(双精度小数型: float) -> float:
    """返回数值的绝对值。

    Args:
        双精度小数型: 要取绝对值的数，正数和零保持原值。
    """
    return abs(双精度小数型)


def 取整(value: float | str) -> int:
    """按 int 规则向零截断，取整(-7.8) 返回 -7。含小数点的文本请用取整数。

    Args:
        value: 传入数值或十进制整数文本。数值有小数时直接舍去小数部分。

    Raises:
        ValueError: 文本不能直接解析成整数，例如 7.8 的文本形式。
    """
    return int(value)


def 求次方(欲求次方数值: float, 次方数: float) -> float | complex:
    """返回底数的指定次幂。负底数的非整数次幂可能得到复数。

    Args:
        欲求次方数值: 幂运算的底数。
        次方数: 指数，负指数表示对相应的正指数幂取倒数。

    Raises:
        ZeroDivisionError: 底数为 0 且指数为负。
    """
    return pow(欲求次方数值, 次方数)


def 求平方根(欲求次方数值: float) -> float:
    """返回实数的非负平方根。

    Args:
        欲求次方数值: 要开平方的非负实数，允许为 0。

    Raises:
        ValueError: 传入了负数。
    """
    return math.sqrt(欲求次方数值)


def 求正弦(欲进行计算的角: float) -> float:
    """返回弧度角的正弦值。

    Args:
        欲进行计算的角: 用弧度表示的角。若已知角度，可用 math.radians 转为弧度。
    """
    return math.sin(欲进行计算的角)


def 求余弦(欲进行计算的角: float) -> float:
    """返回弧度角的余弦值。

    Args:
        欲进行计算的角: 用弧度表示的角。若已知角度，可用 math.radians 转为弧度。
    """
    return math.cos(欲进行计算的角)


def 求正切(欲进行计算的角: float) -> float:
    """返回弧度角的正切值。

    Args:
        欲进行计算的角: 用弧度表示的角。若已知角度，可用 math.radians 转为弧度。
    """
    return math.tan(欲进行计算的角)


def 求反正切(欲求其反正切值的数值: float) -> float:
    """返回反正切角，单位为弧度。

    Args:
        欲求其反正切值的数值: 已知的正切值，例如直线的斜率。
    """
    return math.atan(欲求其反正切值的数值)


def 置随机数种子(欲置入的种子数值: int | float | str | bytes | bytearray | None = None) -> None:
    """设置 random 模块的全局种子。传相同种子可复现序列，省略时由系统初始化。

    Args:
        欲置入的种子数值: 复现随机序列时传入固定值。传入 None 会重新初始化全局随机数生成器。
    """
    random.seed(欲置入的种子数值)


def 取随机数(欲取随机数的最小值: int, 欲取随机数的最大值: int) -> int:
    """返回包含上下界的随机整数。

    Args:
        欲取随机数的最小值: 允许返回的最小整数。
        欲取随机数的最大值: 允许返回的最大整数。若两端相等，结果恒为该值。

    Raises:
        ValueError: 最小值大于最大值。
    """
    return random.randint(欲取随机数的最小值, 欲取随机数的最大值)


def 保留位数(数值: float, 位数: int = 2) -> str:
    """返回定点格式文本，小数位不足时补零。位数应为非负整数。

    Args:
        数值: 要显示的数值，结果为文本，适合保留末尾的零。
        位数: 小数点后保留的位数。填 0 时省去小数点。

    Raises:
        ValueError: 位数为负数。

    Examples:
        from pyefun.基础 import 保留位数

        assert 保留位数(8.5) == "8.50"
        assert 保留位数(8.75, 1) == "8.8"
    """
    return format(数值, f".{位数}f")


def 取最小数(数值列表: Iterable[float]) -> float:
    """返回最小数值。

    Args:
        数值列表: 至少包含一个数的可迭代对象，例如列表、range 或生成器。

    Raises:
        ValueError: 没有可比较的元素。
    """
    # 非空 range 严格单调，末项由索引取得，不能假定步长能整除区间长度。
    if type(数值列表) is range and 数值列表:
        return 数值列表[0] if 数值列表.step > 0 else 数值列表[-1]
    return min(数值列表)


def 取最大数(数值列表: Iterable[float]) -> float:
    """返回最大数值。

    Args:
        数值列表: 至少包含一个数的可迭代对象，例如列表、range 或生成器。

    Raises:
        ValueError: 没有可比较的元素。
    """
    if type(数值列表) is range and 数值列表:
        return 数值列表[-1] if 数值列表.step > 0 else 数值列表[0]
    return max(数值列表)


def 向下取整(数值: float) -> int:
    """返回不大于该数的最大整数，例如 -7.8 得到 -8。

    Args:
        数值: 要向负无穷方向取整的数，整数保持原值。
    """
    return math.floor(数值)


def 向上取整(数值: float) -> int:
    """返回不小于该数的最小整数，例如 -7.8 得到 -7。

    Args:
        数值: 要向正无穷方向取整的数，整数保持原值。
    """
    return math.ceil(数值)


def 取整数(val: str | float) -> int:
    """按到整数的规则转换，直接解析整数文本，小数向零截断。

    Args:
        val: 数值或数字文本，允许小数点和科学计数法。

    Raises:
        ValueError: 文本无法转换、值为 NaN 或整数文本超过 Python 的位数限制。
        OverflowError: 浮点值为正无穷或负无穷。
    """
    return _到整数(val)
