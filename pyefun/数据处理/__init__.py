"""数据处理领域入口，提供json函数、配置项、环境变量相关接口。"""

from typing import TYPE_CHECKING as _检查类型

from .. import _按需导出

if _检查类型:
    from ..核心易函数支持库.json函数 import (
        json到文本,
        json加载,
    )
    from ..核心易函数支持库.环境变量 import (
        取环境变量,
        取系统所有环境变量,
        环境变量_从文本中加载至系统,
        环境变量_从文本中解析,
        环境变量_获取,
        环境变量_设置,
        置环境变量,
    )
    from ..核心易函数支持库.配置项 import (
        配置项,
    )

__all__ = [
    "json到文本",
    "json加载",
    "配置项",
    "环境变量_从文本中解析",
    "环境变量_从文本中加载至系统",
    "取系统所有环境变量",
    "取环境变量",
    "置环境变量",
    "环境变量_获取",
    "环境变量_设置",
]


def _来源():
    from ..核心易函数支持库 import 环境变量

    yield 环境变量

    from ..核心易函数支持库 import json函数

    yield json函数

    from ..核心易函数支持库 import 配置项

    yield 配置项


__getattr__, __dir__ = _按需导出(globals(), _来源)
