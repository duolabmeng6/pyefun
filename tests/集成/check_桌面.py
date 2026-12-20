"""在 Windows 核对手册和本进程隐藏窗口的坐标，不触发键鼠或截图。"""

import ast
import inspect
import os
import re
import sys
from pathlib import Path

import pytest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(sys.platform != "win32", reason="需要 Windows 窗口系统"),
]


def test_手册与安装的窗口函数签名一致():
    from pyefun.模块 import winapi

    分册 = Path(__file__).resolve().parents[2] / "docs" / "函数手册" / "模块.md"
    章节 = 分册.read_text("utf-8").split("## pyefun.模块.winapi\n")[1].split("\n## ")[0]
    条目 = dict(re.findall(r"^### (\w+)\n(.*?)(?=^### |\Z)", 章节, re.M | re.S))
    函数 = {
        名称: 对象
        for 名称, 对象 in inspect.getmembers(winapi, inspect.isfunction)
        if 对象.__module__ == winapi.__name__ and not 名称.startswith("_")
    }
    assert 条目.keys() == 函数.keys()
    for 名称, 对象 in 函数.items():
        参数 = inspect.signature(对象).parameters
        各行 = re.findall(r"^\| `(\w+)` \| [^|]+ \| ([^|]+) \| [^|]+ \|$", 条目[名称], re.M)
        assert [行[0] for 行 in 各行] == list(参数), 名称
        for 键, 要求 in 各行:
            assert ("必填" in 要求) == (参数[键].default is inspect.Parameter.empty), (名称, 键)
            if 默认 := re.search(r"默认 `(.+)`", 要求):
                assert ast.literal_eval(默认[1]) == 参数[键].default, (名称, 键)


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
