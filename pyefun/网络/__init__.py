"""网络领域入口，提供网络请求、网络实用函数相关接口。"""

from typing import TYPE_CHECKING as _检查类型

from .. import _按需导出

if _检查类型:
    from ..核心易函数支持库.网络实用函数 import (
        网页_取外网IP,
        取本机ip地址,
        检测端口是否被占用,
    )
    from ..核心易函数支持库.网络请求 import (
        ehttp响应类,
        eRequests,
        屏蔽Requests中的警告信息,
        网址_取域名,
    )

__all__ = [
    "ehttp响应类",
    "网址_取域名",
    "屏蔽Requests中的警告信息",
    "eRequests",
    "网页_取外网IP",
    "取本机ip地址",
    "检测端口是否被占用",
]


def _来源():
    from ..核心易函数支持库 import 网络实用函数, 网络请求

    return (网络实用函数, 网络请求)


__getattr__, __dir__ = _按需导出(globals(), _来源)
