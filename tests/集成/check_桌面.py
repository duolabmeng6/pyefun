"""只操作本进程的 Windows 隐藏窗口和临时文件，不触发键鼠或截图。"""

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


@pytest.fixture
def 收货窗口():
    import win32api
    import win32con
    import win32gui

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
        assert not win32gui.IsWindowVisible(窗口)
        yield 窗口, 标题
    finally:
        win32gui.DestroyWindow(窗口)


def test_临时窗口的边界和查找区域(收货窗口):
    from pyefun.模块 import winapi
    from pyefun.模块.自动化模块 import 自动化模块

    窗口, 标题 = 收货窗口
    桌面 = 自动化模块()
    assert winapi.窗口_取窗口句柄("Static", 标题) == 窗口
    assert winapi.窗口_取窗口标题(窗口) == 标题
    assert winapi.窗口_取窗口矩形(窗口) == (40, 50, 280, 170)
    区域 = 桌面.获取窗口找字区域(窗口)
    assert 区域 == (40, 50, 240, 120)
    assert 桌面.获取中心点位置(区域) == (160, 110)
    winapi.窗口_调整(窗口, 50, 90, 320, 180)
    assert 桌面.获取窗口找字区域(窗口) == (50, 90, 320, 180)


def test_隐藏窗口录入修改并清空中文单号(收货窗口):
    import win32api
    import win32con
    import win32gui

    from pyefun.模块 import winapi

    窗口, 标题 = 收货窗口
    实例 = win32api.GetModuleHandle(None)
    标签 = win32gui.CreateWindow(
        "STATIC", "单号", win32con.WS_CHILD, 5, 10, 50, 25, 窗口, 1, 实例, None
    )
    输入框 = win32gui.CreateWindow(
        "EDIT", "", win32con.WS_CHILD, 55, 10, 165, 25, 窗口, 2, 实例, None
    )
    assert set(winapi.窗口_枚举子窗口句柄(窗口)) == {标签, 输入框}
    assert winapi.窗口_取窗口类名(输入框).lower() == "edit"
    for 单号 in (
        "沪仓-00012",
        "📦 青梅 0013",
        "仓" * 511,
        "📦" * 256,
        "补录" * 300,
        "仓" * 510 + "📦货",
        "",
    ):
        assert winapi.窗口_发送文本(输入框, 单号)
        长度 = len(单号.encode("utf-16-le")) // 2
        assert win32gui.GetWindowTextLength(输入框) == 长度
        assert winapi.窗口_发送信息2(输入框, win32con.WM_GETTEXTLENGTH) == 长度
        assert winapi.窗口_取窗口文本长度(输入框) == 长度 + 1
        assert winapi.窗口_取窗口文本内容(输入框) == 单号
        assert winapi.窗口_取窗口标题(输入框) == 单号
    assert winapi.窗口_取窗口文本内容(标签) == "单号"
    assert winapi.窗口_取窗口标题(窗口) == 标题
    assert not win32gui.IsWindowVisible(窗口)


def test_临时交接文件设置只读后恢复(tmp_path):
    import stat

    from pyefun.模块 import winapi

    assert Path(winapi.系统_取Python目录()) == Path(sys.executable).parent
    文件 = tmp_path / "入库 0013.txt"
    文件.write_text("青梅果汁", encoding="utf-8")
    try:
        assert winapi.文件_置只读Ex(str(文件))
        assert 文件.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY
        assert winapi.文件_置正常Ex(str(文件))
        assert not 文件.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY
        assert 文件.read_text("utf-8") == "青梅果汁"
    finally:
        文件.chmod(stat.S_IWRITE)
