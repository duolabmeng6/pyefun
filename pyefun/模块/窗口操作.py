"""使用 PyGetWindow 操作当前桌面，依赖对应平台的窗口支持。

安装 `pyefun[automation]` 后，在受支持的图形桌面中使用。
"""

from __future__ import annotations

from collections.abc import Callable as _Callable
from importlib import import_module as _导入模块
from typing import Any


class 窗口操作:
    """按标题查找窗口或枚举窗口对象。PyGetWindow 需图形桌面，完整接口依赖 Windows。"""

    def __init__(self) -> None:
        """加载 PyGetWindow 窗口管理接口。

        Raises:
            ModuleNotFoundError: 缺少 PyGetWindow 或其依赖。
            NotImplementedError: 当前平台不支持 PyGetWindow。
        """
        try:
            self._gw = _导入模块("pygetwindow")
        except ModuleNotFoundError as 错误:
            if 错误.name != "pygetwindow":
                raise
            raise ModuleNotFoundError(
                "窗口操作需要 PyGetWindow，请安装 pyefun[automation]。", name="pygetwindow"
            ) from 错误
        except NotImplementedError as 错误:
            raise NotImplementedError(
                "PyGetWindow 不支持当前系统的窗口操作，请在 Windows 图形桌面使用。"
            ) from 错误

    def _调用(self, 名称: str, *参数: str) -> list:
        """部分平台只提供标题列表，按实际调用检查支持情况。"""
        方法: _Callable[..., list] | None = getattr(self._gw, 名称, None)
        if not callable(方法):
            raise NotImplementedError(
                f"当前系统的 PyGetWindow 不支持 {名称}，请在 Windows 上使用。"
            )
        return 方法(*参数)

    def 获取窗口(self, 窗口名称: str) -> Any:
        """返回首个匹配的窗口对象，无匹配时返回 False。

        Args:
            窗口名称: 要在窗口标题中查找的文字。多个匹配项只取第一个。

        Raises:
            NotImplementedError: 当前平台的 PyGetWindow 不支持按标题查找。
        """
        窗口 = self._调用("getWindowsWithTitle", 窗口名称)
        return 窗口[0] if 窗口 else False

    def 获取所有窗口标题(self) -> list[str]:
        """返回当前桌面的窗口标题列表。"""
        return self._调用("getAllTitles")

    def 获取所有窗口句柄(self) -> list:
        """返回 PyGetWindow 窗口对象列表。"""
        return self._调用("getAllWindows")
