"""阿里云函数计算。访问客户端类时加载可选 SDK。"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .fc import 阿里云函数计算

__all__ = ["阿里云函数计算"]


def __getattr__(name: str) -> Any:
    """保留子包入口，未使用客户端时不加载 fc2。"""
    if name != "阿里云函数计算":
        raise AttributeError(name)
    from .fc import 阿里云函数计算

    return 阿里云函数计算
