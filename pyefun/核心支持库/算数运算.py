"""常用数学运算。三角函数统一使用弧度。"""

import math
import random
from collections.abc import Iterable

from .类型转换 import 到整数 as _到整数


def 四舍五入(欲被四舍五入的数值: float, 被舍入的位置: int) -> float:
    """按 Python round 舍入，正位数保留小数，负位数舍入整数部分。

    两个结果同样近时取偶数，例如 四舍五入(2.5, 0) 返回 2.0。
    """
    return round(欲被四舍五入的数值, 被舍入的位置)


def 取绝对值(双精度小数型: float) -> float:
    """返回数值的绝对值。"""
    return abs(双精度小数型)


def 取整(value: float | str) -> int:
    """按 int 规则向零截断，取整(-7.8) 返回 -7。含小数点的文本请用取整数。"""
    return int(value)


def 求次方(欲求次方数值: float, 次方数: float) -> float | complex:
    """返回底数的指定次幂。负底数的非整数次幂可能得到复数。"""
    return pow(欲求次方数值, 次方数)


def 求平方根(欲求次方数值: float) -> float:
    """返回非负实数的平方根，负数引发 ValueError。"""
    return math.sqrt(欲求次方数值)


def 求正弦(欲进行计算的角: float) -> float:
    """返回弧度角的正弦值。"""
    return math.sin(欲进行计算的角)


def 求余弦(欲进行计算的角: float) -> float:
    """返回弧度角的余弦值。"""
    return math.cos(欲进行计算的角)


def 求正切(欲进行计算的角: float) -> float:
    """返回弧度角的正切值。"""
    return math.tan(欲进行计算的角)


def 求反正切(欲求其反正切值的数值: float) -> float:
    """返回反正切角，单位为弧度。"""
    return math.atan(欲求其反正切值的数值)


def 置随机数种子(欲置入的种子数值: int | float | str | bytes | bytearray | None = None) -> None:
    """设置 random 模块的全局种子。传相同种子可复现序列，省略时由系统初始化。"""
    random.seed(欲置入的种子数值)


def 取随机数(欲取随机数的最小值: int, 欲取随机数的最大值: int) -> int:
    """返回包含上下界的随机整数。最小值大于最大值时引发 ValueError。"""
    return random.randint(欲取随机数的最小值, 欲取随机数的最大值)


def 保留位数(数值: float, 位数: int = 2) -> str:
    """返回定点格式文本，小数位不足时补零。位数应为非负整数。"""
    return format(数值, f".{位数}f")


def 取最小数(数值列表: Iterable[float]) -> float:
    """返回最小数值，空序列引发 ValueError。"""
    # 非空 range 严格单调，末项由索引取得，不能假定步长能整除区间长度。
    if type(数值列表) is range and 数值列表:
        return 数值列表[0] if 数值列表.step > 0 else 数值列表[-1]
    return min(数值列表)


def 取最大数(数值列表: Iterable[float]) -> float:
    """返回最大数值，空序列引发 ValueError。"""
    if type(数值列表) is range and 数值列表:
        return 数值列表[-1] if 数值列表.step > 0 else 数值列表[0]
    return max(数值列表)


def 向下取整(数值: float) -> int:
    """返回不大于该数的最大整数，例如 -7.8 得到 -8。"""
    return math.floor(数值)


def 向上取整(数值: float) -> int:
    """返回不小于该数的最小整数，例如 -7.8 得到 -7。"""
    return math.ceil(数值)


def 取整数(val: str | float) -> int:
    """同到整数。整数文本超出 Python 位数限制抛出 ValueError。小数和科学计数法按浮点数向零截断。"""
    return _到整数(val)
