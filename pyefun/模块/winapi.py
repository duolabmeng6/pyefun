"""Windows 桌面辅助函数，依赖 pywin32。使用异常处理装饰器的函数遇到错误返回 False。"""

from __future__ import annotations

import os
import subprocess
import sys

import win32api
import win32clipboard as w
import win32con
import win32gui
from win32api import GetSystemMetrics

from pyefun.核心支持库.公用函数 import 异常处理返回类型逻辑型

(
    按键_A,
    按键_B,
    按键_C,
    按键_D,
    按键_E,
    按键_F,
    按键_G,
    按键_H,
    按键_I,
    按键_J,
    按键_K,
    按键_L,
    按键_M,
    按键_N,
    按键_O,
    按键_P,
    按键_Q,
    按键_R,
    按键_S,
    按键_T,
    按键_U,
    按键_V,
    按键_W,
    按键_X,
    按键_Y,
    按键_Z,
) = (
    65,
    66,
    67,
    68,
    69,
    70,
    71,
    72,
    73,
    74,
    75,
    76,
    77,
    78,
    79,
    80,
    81,
    82,
    83,
    84,
    85,
    86,
    87,
    88,
    89,
    90,
)
按键_0_, 按键_1_, 按键_2_, 按键_3_, 按键_4_, 按键_5_, 按键_6_, 按键_7_, 按键_8_, 按键_9_ = (
    48,
    49,
    50,
    51,
    52,
    53,
    54,
    55,
    56,
    57,
)
按键_0, 按键_1, 按键_2, 按键_3, 按键_4, 按键_5, 按键_6, 按键_7, 按键_8, 按键_9 = (
    96,
    97,
    98,
    99,
    100,
    101,
    102,
    103,
    104,
    105,
)
(
    按键_F1,
    按键_F2,
    按键_F3,
    按键_F4,
    按键_F5,
    按键_F6,
    按键_F7,
    按键_F8,
    按键_F9,
    按键_F10,
    按键_F11,
    按键_F12,
) = (112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123)
按键_乘, 按键_加, 按键_小回车, 按键_减, 按键_点, 按键_除 = (106, 107, 108, 109, 110, 111)
(
    按键_退格,
    按键_TAB,
    按键_清除键,
    按键_回车,
    按键_SHIFT,
    按键_CONTROL,
    按键_ALT,
    按键_大小写键,
    按键_ESC,
    按键_空格,
    按键_PAGE_UP,
    按键_PAGE_DOWN,
    按键_END,
    按键_HOME,
    按键_向左,
    按键_向上,
) = (8, 9, 12, 13, 16, 17, 18, 20, 27, 32, 33, 34, 35, 36, 37, 38)
(
    按键_向右,
    按键_向下,
    按键_INS,
    按键_DEL,
    按键_NUM,
    按键_冒号键,
    按键_等号键,
    按键_逗号键,
    按键_下划线键,
    按键_句号键,
    按键_问号键,
    按键_波浪键,
    按键_左括号,
    按键_斜杠键,
    按键_右括号,
    按键_引号键,
) = (39, 40, 45, 46, 144, 186, 187, 188, 189, 190, 191, 192, 219, 220, 221, 222)
按键_音量加, 按键_音量减, 按键_停止, 按键_静音, 按键_浏览器, 按键_邮件, 按键_搜索, 按键_搜餐 = (
    175,
    174,
    179,
    173,
    172,
    180,
    170,
    171,
)
按键_WIN = 91


@异常处理返回类型逻辑型
def 窗口_置父窗口(子窗口句柄: int, 父窗口句柄: int) -> int:
    """将子窗口嵌入父窗口，返回原父窗口句柄。"""
    return win32gui.SetParent(子窗口句柄, 父窗口句柄)


@异常处理返回类型逻辑型
def 鼠标_移动(x: int, y: int) -> None:
    """将鼠标移动到桌面像素坐标。"""
    win32api.SetCursorPos((x, y))


@异常处理返回类型逻辑型
def 鼠标_点击(按键: int = 0, 类型: int = 0, x: int = 0, y: int = 0) -> None:
    """在当前位置操作左、中、右键（0、1、2）。类型 0、1、2 表示点击、按下、弹起，保留 x、y 参数。"""
    代码 = {(0, 1): 2, (0, 2): 4, (1, 1): 32, (1, 2): 64, (2, 1): 8, (2, 2): 16}
    按键类型 = {1: (32, 64), 2: (8, 16)}
    if (按键, 类型) not in 代码:
        键码 = 按键类型[按键] if 按键 in 按键类型 else (2, 4)
        win32api.mouse_event(键码[0], 0, 0, 0, 0)
        win32api.mouse_event(键码[1], 0, 0, 0, 0)
    else:
        win32api.mouse_event(代码[按键, 类型], 0, 0, 0, 0)


@异常处理返回类型逻辑型
def 键盘_点击(键码: int, 类型: int = 0) -> None:
    """根据虚拟键码操作按键，类型 0、1、2 分别表示点击、按下、弹起。"""
    if 类型 == 1:
        win32api.keybd_event(键码, 0, 0, 0)
    elif 类型 == 2:
        win32api.keybd_event(键码, 0, win32con.KEYEVENTF_KEYUP, 0)
    else:
        win32api.keybd_event(键码, 0, 0, 0)
        win32api.keybd_event(键码, 0, win32con.KEYEVENTF_KEYUP, 0)


@异常处理返回类型逻辑型
def 窗口_取窗口句柄(类名: str | None = None, 标题: str | None = None) -> int:
    """返回首个匹配类名和标题的窗口句柄，未找到返回 0。"""
    return win32gui.FindWindow(类名, 标题)


@异常处理返回类型逻辑型
def 窗口_取坐标处窗口句柄(x: int, y: int) -> int:
    """返回屏幕上指定坐标处的窗口句柄。"""
    return win32gui.WindowFromPoint((x, y))


@异常处理返回类型逻辑型
def 窗口_取窗口类名(窗口句柄: int) -> str:
    """返回窗口注册类名。"""
    return win32gui.GetClassName(窗口句柄)


@异常处理返回类型逻辑型
def 窗口_取窗口标题(窗口句柄: int) -> str:
    """返回窗口标题。"""
    return win32gui.GetWindowText(窗口句柄)


@异常处理返回类型逻辑型
def 窗口_取窗口矩形(窗口句柄: int) -> tuple[int, int, int, int]:
    """返回左、上、右、下边界的屏幕坐标。"""
    return win32gui.GetWindowRect(窗口句柄)


@异常处理返回类型逻辑型
def 窗口_枚举子窗口句柄(窗口句柄: int) -> list[int]:
    """返回指定窗口的所有子窗口句柄。"""
    hwndChildList = []
    win32gui.EnumChildWindows(窗口句柄, lambda hwnd, param: param.append(hwnd), hwndChildList)
    return hwndChildList


@异常处理返回类型逻辑型
def 窗口_发送信息(窗口句柄: int, 消息类型: int, 参数1: int | str = 0, 参数2: int | str = 0) -> None:
    """将消息放入窗口队列，不等待处理完成。"""
    return win32gui.PostMessage(窗口句柄, 消息类型, 参数1, 参数2)


@异常处理返回类型逻辑型
def 窗口_发送信息2(窗口句柄: int, 消息类型: int, 参数1: int | str = 0, 参数2: int | str = 0) -> int:
    """同步发送窗口消息，返回处理结果。"""
    return win32gui.SendMessage(窗口句柄, 消息类型, 参数1, 参数2)


@异常处理返回类型逻辑型
def 窗口_发送文本(窗口句柄: int, 内容: str) -> int:
    """通过 WM_SETTEXT 设置文本，返回消息处理结果。"""
    return win32api.SendMessage(窗口句柄, win32con.WM_SETTEXT, 0, 内容)


@异常处理返回类型逻辑型
def 窗口_取窗口文本长度(窗口句柄: int) -> int:
    """返回读取文本所需的字符数，包括结束符。"""
    return win32api.SendMessage(窗口句柄, win32con.WM_GETTEXTLENGTH, 0, 0) + 1


@异常处理返回类型逻辑型
def 窗口_取窗口文本内容(窗口句柄: int) -> str:
    """读取控件文本，不含末尾空字符。"""
    bufSize = win32api.SendMessage(窗口句柄, win32con.WM_GETTEXTLENGTH, 0, 0) + 1
    strBuf = win32gui.PyMakeBuffer(2 * bufSize)
    length = win32gui.SendMessage(窗口句柄, win32con.WM_GETTEXT, bufSize, strBuf)
    address, _ = win32gui.PyGetBufferAddressAndLen(strBuf)
    text = win32gui.PyGetString(address, length)
    return text


@异常处理返回类型逻辑型
def 窗口_关闭窗口(窗口句柄: int) -> None:
    """异步提交关闭请求。"""
    return win32gui.PostMessage(窗口句柄, win32con.WM_CLOSE, 0, 0)


@异常处理返回类型逻辑型
def 窗口_是否最小化(窗口句柄: int) -> bool:
    """判断指定窗口是否最小化。"""
    return bool(win32gui.IsIconic(窗口句柄))


@异常处理返回类型逻辑型
def 窗口_最大化(窗口句柄: int) -> bool:
    """最大化窗口，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_MAXIMIZE))


@异常处理返回类型逻辑型
def 窗口_最大化2(窗口句柄: int) -> bool:
    """激活并最大化，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_SHOWMAXIMIZED))


@异常处理返回类型逻辑型
def 窗口_最小化(窗口句柄: int) -> bool:
    """最小化窗口，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_MINIMIZE))


@异常处理返回类型逻辑型
def 窗口_最小化2(窗口句柄: int) -> bool:
    """激活并最小化，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_SHOWMINIMIZED))


@异常处理返回类型逻辑型
def 窗口_最小化3(窗口句柄: int) -> bool:
    """最小化但不改变激活窗口，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_SHOWMINNOACTIVE))


@异常处理返回类型逻辑型
def 窗口_隐藏窗口(窗口句柄: int) -> bool:
    """隐藏窗口，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_HIDE))


@异常处理返回类型逻辑型
def 窗口_显示窗口(窗口句柄: int) -> bool:
    """显示窗口，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_SHOW))


@异常处理返回类型逻辑型
def 窗口_显示窗口2(窗口句柄: int) -> bool:
    """恢复显示，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_RESTORE))


@异常处理返回类型逻辑型
def 窗口_显示窗口3(窗口句柄: int) -> bool:
    """显示但不激活，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_SHOWNA))


@异常处理返回类型逻辑型
def 窗口_显示窗口4(窗口句柄: int) -> bool:
    """按最近的位置和大小显示且不激活，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_SHOWNOACTIVATE))


@异常处理返回类型逻辑型
def 窗口_显示窗口5(窗口句柄: int) -> bool:
    """激活并恢复正常显示，返回原先是否可见。"""
    return bool(win32gui.ShowWindow(窗口句柄, win32con.SW_SHOWNORMAL))


@异常处理返回类型逻辑型
def 窗口_调整(窗口句柄: int, 左边: int, 顶边: int, 宽度: int, 高度: int) -> None:
    """按像素移动并调整窗口尺寸。"""
    return win32gui.MoveWindow(窗口句柄, 左边, 顶边, 宽度, 高度, True)


@异常处理返回类型逻辑型
def 窗口_调整2(窗口句柄: int, 左边: int, 顶边: int, 宽度: int, 高度: int) -> None:
    """移动窗口并将其置顶显示。"""
    return win32gui.SetWindowPos(
        窗口句柄, win32con.HWND_TOPMOST, 左边, 顶边, 宽度, 高度, win32con.SWP_SHOWWINDOW
    )


@异常处理返回类型逻辑型
def 窗口_置焦点(窗口句柄: int) -> None:
    """尝试激活指定窗口。"""
    return win32gui.SetForegroundWindow(窗口句柄)


@异常处理返回类型逻辑型
def 窗口_置后台(窗口句柄: int) -> int:
    """将设备上下文的背景模式设为透明，返回原模式。"""
    return win32gui.SetBkMode(窗口句柄, win32con.TRANSPARENT)


def _MyCallback(hwnd: int, extra: dict) -> None:
    """按句柄记录顶级窗口的十六进制句柄、类名与标题。"""
    windows = extra
    temp = []
    temp.append(hex(hwnd))
    temp.append(win32gui.GetClassName(hwnd))
    temp.append(win32gui.GetWindowText(hwnd))
    windows[hwnd] = temp


@异常处理返回类型逻辑型
def 窗口_取所有顶级窗口句柄() -> dict[int, list[str]]:
    """返回从窗口句柄到十六进制句柄、类名和标题的映射。"""
    windows = {}
    win32gui.EnumWindows(_MyCallback, windows)
    return windows


@异常处理返回类型逻辑型
def 取剪辑版文本() -> bytes:
    """返回剪贴板 CF_TEXT 字节，调用者应按本地编码解码。"""
    w.OpenClipboard()
    try:
        return w.GetClipboardData(win32con.CF_TEXT)
    finally:
        w.CloseClipboard()


@异常处理返回类型逻辑型
def 置剪辑版文本(内容: str) -> bool:
    """清空剪贴板并写入文本。"""
    w.OpenClipboard()
    try:
        w.EmptyClipboard()
        w.SetClipboardText(内容)
    finally:
        w.CloseClipboard()
    return True


@异常处理返回类型逻辑型
def 运行程序(文件路径: str, 参数: str = "", 初始目录: str = "", 显示窗口: bool = True) -> int:
    """打开本地文件或运行程序，返回系统 ShellExecute 结果。"""
    return win32api.ShellExecute(1, "open", 文件路径, 参数, 初始目录, 显示窗口)


@异常处理返回类型逻辑型
def 信息框(内容: str, 标题: str | None = "提示", 类型: int = 0, 图标: int = 0) -> int:
    """显示系统消息框，返回选中按钮的系统编号。"""
    按钮类型 = {
        0: win32con.MB_OK,
        1: win32con.MB_OKCANCEL,
        2: win32con.MB_YESNO,
        3: win32con.MB_YESNOCANCEL,
        4: win32con.MB_ABORTRETRYIGNORE,
    }
    图标类型 = {
        0: 0,
        1: win32con.MB_ICONASTERISK,
        2: win32con.MB_ICONEXCLAMATION,
        3: win32con.MB_ICONERROR,
    }
    return win32api.MessageBox(None, 内容, 标题, 按钮类型[类型] | 图标类型[图标])


@异常处理返回类型逻辑型
def 系统_建立关联文件(后缀: str, 程序路径: str, 图标: str | None = None) -> bool:
    """将文件后缀关联到程序路径，写入注册表需要相应权限。"""
    程序名 = os.path.splitext(程序路径)[0]
    图标 = 图标 if 图标 else 程序路径
    key = win32api.RegOpenKey(win32con.HKEY_CLASSES_ROOT, "", 0, win32con.KEY_READ)
    win32api.RegCreateKey(key, 后缀)
    win32api.RegCreateKey(key, 程序名 + "\\BrowserFlags")
    win32api.RegCreateKey(key, 程序名 + "\\EditFlags")
    win32api.RegCreateKey(key, 程序名 + "\\DefaultIcon\\")
    win32api.RegCreateKey(key, 程序名 + "\\shell\\")
    win32api.RegCreateKey(key, 程序名 + "\\shell\\open\\command\\")
    win32api.RegCloseKey(key)
    key = win32api.RegOpenKey(win32con.HKEY_CLASSES_ROOT, "", 0, win32con.KEY_READ)
    win32api.RegSetValue(key, 后缀, win32con.REG_SZ, 程序名)
    win32api.RegSetValue(key, 程序名 + "\\BrowserFlags", win32con.REG_SZ, "8")
    win32api.RegSetValue(key, 程序名 + "\\EditFlags", win32con.REG_SZ, "0")
    win32api.RegSetValue(key, 程序名 + "\\DefaultIcon\\", win32con.REG_SZ, '"{}"'.format(图标))
    win32api.RegSetValue(key, 程序名 + "\\shell\\", win32con.REG_SZ, "open")
    win32api.RegSetValue(
        key, 程序名 + "\\shell\\open\\command\\", win32con.REG_SZ, '{} "%1"'.format(程序路径)
    )
    win32api.RegCloseKey(key)
    return True


@异常处理返回类型逻辑型
def 系统_取Python目录() -> str:
    """返回当前解释器的所在目录，末尾包含路径分隔符。"""
    return os.path.dirname(sys.executable) + os.sep


@异常处理返回类型逻辑型
def 文件_置隐藏Ex(路径: str) -> bool:
    """将文件属性设置为隐藏。"""
    win32api.SetFileAttributes(路径, win32con.FILE_ATTRIBUTE_HIDDEN)
    return True


@异常处理返回类型逻辑型
def 文件_置只读Ex(路径: str) -> bool:
    """将文件属性设置为只读。"""
    win32api.SetFileAttributes(路径, win32con.FILE_ATTRIBUTE_READONLY)
    return True


@异常处理返回类型逻辑型
def 文件_置系统文件Ex(路径: str) -> bool:
    """将文件属性设置为系统文件。"""
    win32api.SetFileAttributes(路径, win32con.FILE_ATTRIBUTE_SYSTEM)
    return True


@异常处理返回类型逻辑型
def 文件_置正常Ex(路径: str) -> bool:
    """恢复文件的普通属性。"""
    win32api.SetFileAttributes(路径, win32con.FILE_ATTRIBUTE_NORMAL)
    return True


@异常处理返回类型逻辑型
def 宽带_拨号(宽带名称: str, 宽带账号: str, 宽带密码: str) -> bool:
    """调用系统 rasdial 拨号，退出码为零时返回 True。"""
    return subprocess.run(["rasdial", 宽带名称, 宽带账号, 宽带密码]).returncode == 0


@异常处理返回类型逻辑型
def 宽带_断开(宽带名称: str) -> bool:
    """请求断开指定的拨号连接。"""
    return subprocess.run(["rasdial", 宽带名称, "/disconnect"]).returncode == 0


def 取屏幕宽度() -> int:
    """返回主显示器宽度，单位为像素。"""
    return GetSystemMetrics(0)


def 取屏幕高度() -> int:
    """返回主显示器高度，单位为像素。"""
    return GetSystemMetrics(1)


def 取鼠标位置() -> tuple[int, int]:
    """返回鼠标在屏幕上的坐标。"""
    return win32api.GetCursorPos()
