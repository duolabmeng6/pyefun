"""阿里云对象存储。访问授权或存储桶类时加载可选 SDK。"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .oss import 初始化Bucket, 获取授权

__all__ = ["获取授权", "初始化Bucket"]


def __getattr__(name: str) -> Any:
    """保留子包入口，未使用客户端时不加载 oss2。"""
    if name not in __all__:
        raise AttributeError(name)
    from . import oss

    return getattr(oss, name)
