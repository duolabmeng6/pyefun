"""时间领域入口，提供日期时间操作、时钟、时间统计相关接口。"""

from typing import TYPE_CHECKING as _检查类型

from .. import _按需导出

if _检查类型:
    from ..核心支持库.日期时间操作 import (
        date,
        now,
        创建日期时间,
        取现行时间,
        取现行时间2,
        取现行时间戳,
        日期到时间戳,
        日期时间,
        时间_设置语言包,
        时间迭代,
    )
    from ..核心支持库.时钟 import (
        时钟,
        时钟周期事件,
    )
    from ..核心易函数支持库.时间统计 import (
        时间统计,
        计时器,
    )

__all__ = [
    "时间_设置语言包",
    "日期时间",
    "取现行时间戳",
    "日期到时间戳",
    "取现行时间",
    "取现行时间2",
    "now",
    "创建日期时间",
    "时间迭代",
    "date",
    "时钟",
    "时钟周期事件",
    "时间统计",
    "计时器",
]


def _来源():
    from ..核心支持库 import 日期时间操作

    yield 日期时间操作

    from ..核心支持库 import 时钟

    yield 时钟

    from ..核心易函数支持库 import 时间统计

    yield 时间统计


__getattr__, __dir__ = _按需导出(globals(), _来源)
