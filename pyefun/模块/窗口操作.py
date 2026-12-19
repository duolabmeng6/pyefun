"""使用 PyGetWindow 操作当前桌面，依赖对应平台的窗口支持。"""

from __future__ import annotations

from typing import Any


class 窗口操作:
    """按标题查找窗口或枚举窗口对象。"""

    def __init__(self) -> None:
        import pygetwindow

        self._gw = pygetwindow

    def 获取窗口(self, 窗口名称: str) -> Any:
        """返回首个匹配的窗口对象，无匹配时返回 False。"""
        窗口 = self._gw.getWindowsWithTitle(窗口名称)
        if 窗口:
            return 窗口[0]
        else:
            return False

    def 获取所有窗口标题(self) -> list[str]:
        """返回当前桌面的窗口标题列表。"""
        return self._gw.getAllTitles()

    def 获取所有窗口句柄(self) -> list:
        """返回 PyGetWindow 窗口对象列表。"""
        return self._gw.getAllWindows()
