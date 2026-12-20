"""在 Windows 上用本进程的隐藏窗口核对坐标，不触发键鼠或截图。"""

import os
import sys

import pytest

pytestmark = pytest.mark.integration


@pytest.mark.skipif(sys.platform != "win32", reason="需要 Windows 窗口系统")
def test_临时窗口的边界和查找区域():
    import win32api
    import win32con
    import win32gui

    from pyefun.模块.winapi import 窗口_取窗口句柄, 窗口_取窗口矩形
    from pyefun.模块.自动化模块 import 自动化模块

    桌面 = 自动化模块()
    标题 = f"PyEfun 临时窗口 {os.getpid()}"
    窗口 = win32gui.CreateWindow(
        "STATIC",
        标题,
        win32con.WS_POPUP,
        40,
        50,
        240,
        120,
        0,
        0,
        win32api.GetModuleHandle(None),
        None,
    )
    try:
        assert 窗口_取窗口句柄("Static", 标题) == 窗口
        assert 窗口_取窗口矩形(窗口) == (40, 50, 280, 170)
        区域 = 桌面.获取窗口找字区域(窗口)
        assert 区域 == (40, 50, 240, 120)
        assert 桌面.获取中心点位置(区域) == (160, 110)
    finally:
        win32gui.DestroyWindow(窗口)
