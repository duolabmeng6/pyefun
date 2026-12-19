"""Pillow 和 OpenCV 图像工具。按使用的后端加载可选依赖。"""

from importlib import import_module
from typing import Any

__all__ = ["图像操作PIL类", "图像操作类"]


def __getattr__(name: str) -> Any:
    """只在访问时导入对应实现，单用 Pillow 时无需安装 OpenCV。"""
    if name not in __all__:
        raise AttributeError(name)
    module = ".图像处理PIL" if name == "图像操作PIL类" else ".图像处理"
    return getattr(import_module(module, __name__), name)
