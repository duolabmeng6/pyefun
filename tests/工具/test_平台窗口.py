"""隔离平台依赖，检查中文窗口接口与系统调用之间的参数和返回值。"""

import importlib.util
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, call

import pytest

from pyefun.模块.窗口操作 import 窗口操作
from pyefun.模块.自动化模块 import 自动化模块


@pytest.fixture
def 视窗(monkeypatch):
    """独立加载包装模块，先注入替身，避免已安装的 pywin32 接触真实桌面。"""
    for 名称 in ("win32gui", "win32clipboard", "win32con", "win32api"):
        monkeypatch.setitem(sys.modules, 名称, MagicMock(name=名称))
    说明 = importlib.util.find_spec("pyefun.模块.winapi")
    模块 = importlib.util.module_from_spec(说明)
    说明.loader.exec_module(模块)
    monkeypatch.setitem(sys.modules, 说明.name, 模块)
    模块.subprocess = Mock()
    return 模块


def test_枚举窗口(视窗):
    系统 = 视窗.win32gui
    系统.GetClassName.return_value = "Edit"
    系统.GetWindowText.return_value = "草稿"
    系统.FindWindow.return_value = 10
    系统.WindowFromPoint.return_value = 11
    系统.GetWindowRect.return_value = (5, 8, 15, 28)
    系统.SetParent.return_value = 12
    系统.EnumChildWindows.side_effect = lambda hwnd, fn, data: fn(11, data)
    系统.EnumWindows.side_effect = lambda fn, data: fn(10, data)
    assert 视窗.窗口_取所有顶级窗口句柄() == {10: ["0xa", "Edit", "草稿"]}
    assert 视窗.窗口_取窗口句柄("Edit", "草稿") == 10
    系统.FindWindow.assert_called_once_with("Edit", "草稿")
    assert 视窗.窗口_取窗口类名(10) == "Edit"
    assert 视窗.窗口_取窗口标题(10) == "草稿"
    系统.GetWindowTextLength.assert_not_called()
    assert 视窗.窗口_取窗口矩形(10) == (5, 8, 15, 28)
    assert 视窗.窗口_取坐标处窗口句柄(6, 9) == 11
    系统.WindowFromPoint.assert_called_once_with((6, 9))
    assert 视窗.窗口_枚举子窗口句柄(10) == [11]
    assert 视窗.窗口_置父窗口(11, 10) == 12
    系统.SetParent.assert_called_once_with(11, 10)


def test_长窗口标题按系统报告的码元数完整读取(视窗, monkeypatch):
    import ctypes

    系统 = 视窗.win32gui
    标题 = "📦" * 255 + "📦单号"
    长度 = len(标题.encode("utf-16-le")) // 2
    系统.GetWindowText.return_value = 标题[:255] + "\ud83d"
    系统.GetWindowTextLength.return_value = 长度
    系统.GetClassName.return_value = "Edit"
    系统.EnumWindows.side_effect = lambda fn, data: fn(10, data)

    def 读取(句柄, 缓冲, 容量):
        assert 句柄.value == 10
        assert 容量 == 长度 + 1
        缓冲.value = 标题
        return 长度

    接口 = Mock()
    接口.user32.GetWindowTextW.side_effect = 读取
    monkeypatch.setattr(ctypes, "windll", 接口, raising=False)
    assert 视窗.窗口_取窗口标题(10) == 标题
    assert 视窗.窗口_取所有顶级窗口句柄() == {10: ["0xa", "Edit", 标题]}


def test_窗口状态(视窗):
    系统 = 视窗.win32gui
    系统.IsIconic.return_value = 0
    assert 视窗.窗口_是否最小化(22) is False
    系统.ShowWindow.return_value = 1
    for 入口, 标记 in [
        (视窗.窗口_最大化, "SW_MAXIMIZE"),
        (视窗.窗口_最大化2, "SW_SHOWMAXIMIZED"),
        (视窗.窗口_最小化, "SW_MINIMIZE"),
        (视窗.窗口_最小化2, "SW_SHOWMINIMIZED"),
        (视窗.窗口_最小化3, "SW_SHOWMINNOACTIVE"),
        (视窗.窗口_隐藏窗口, "SW_HIDE"),
        (视窗.窗口_显示窗口, "SW_SHOW"),
        (视窗.窗口_显示窗口2, "SW_RESTORE"),
        (视窗.窗口_显示窗口3, "SW_SHOWNA"),
        (视窗.窗口_显示窗口4, "SW_SHOWNOACTIVATE"),
        (视窗.窗口_显示窗口5, "SW_SHOWNORMAL"),
    ]:
        assert 入口(22) is True
        系统.ShowWindow.assert_called_with(22, getattr(视窗.win32con, 标记))
    视窗.窗口_调整(22, 10, 20, 30, 40)
    系统.MoveWindow.assert_called_once_with(22, 10, 20, 30, 40, True)
    视窗.窗口_调整2(22, 10, 20, 30, 40)
    系统.SetWindowPos.assert_called_once_with(
        22, 视窗.win32con.HWND_TOPMOST, 10, 20, 30, 40, 视窗.win32con.SWP_SHOWWINDOW
    )
    视窗.窗口_置焦点(22)
    系统.SetForegroundWindow.assert_called_once_with(22)
    视窗.窗口_置后台(22)
    系统.SetBkMode.assert_called_once_with(22, 视窗.win32con.TRANSPARENT)


def test_消息与文本缓冲区(视窗):
    系统, 常量 = 视窗.win32gui, 视窗.win32con
    视窗.窗口_发送信息(2, 4, 5, 6)
    视窗.窗口_关闭窗口(2)
    assert 系统.PostMessage.call_args_list == [call(2, 4, 5, 6), call(2, 常量.WM_CLOSE, 0, 0)]
    系统.SendMessage.return_value = 2
    assert 视窗.窗口_发送信息2(2, 4) == 2
    系统.SendMessage.assert_called_once_with(2, 4, 0, 0)
    视窗.win32api.SendMessage.return_value = 2
    assert 视窗.窗口_发送文本(2, "中文") == 2
    视窗.win32api.SendMessage.assert_called_once_with(2, 常量.WM_SETTEXT, 0, "中文")
    assert 视窗.窗口_取窗口文本长度(2) == 3

    def 读取(句柄, 消息, 容量, 缓冲):
        assert (句柄, 消息, 容量) == (2, 常量.WM_GETTEXT, 3)
        assert len(缓冲) == 容量
        缓冲.value = "中文"
        return 2

    系统.SendMessage.side_effect = 读取
    assert 视窗.窗口_取窗口文本内容(2) == "中文"
    常量.MB_YESNO, 常量.MB_ICONERROR = 1, 8
    视窗.win32api.MessageBox.return_value = 6
    assert 视窗.信息框("是否保存", 类型=2, 图标=3) == 6
    视窗.win32api.MessageBox.assert_called_once_with(None, "是否保存", "提示", 9)


def test_剪贴板释放(视窗):
    板 = 视窗.w
    板.GetClipboardData.side_effect = [b"abc", OSError()]
    assert 视窗.取剪辑版文本() == b"abc"
    assert 视窗.取剪辑版文本() is False
    assert 视窗.置剪辑版文本("文本") is True
    板.EmptyClipboard.assert_called_once_with()
    板.SetClipboardText.assert_called_once_with("文本")
    assert 板.CloseClipboard.call_count == 板.OpenClipboard.call_count == 3


def test_虚拟键码保留两组数字与旧键名(视窗):
    for 字 in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        名称 = f"按键_{字}_" if 字.isdigit() else f"按键_{字}"
        assert getattr(视窗, 名称) == ord(字)
    assert [getattr(视窗, f"按键_{数}") for 数 in range(10)] == list(range(96, 106))
    assert [getattr(视窗, f"按键_F{数}") for 数 in range(1, 13)] == list(range(112, 124))
    assert (视窗.按键_向左, 视窗.按键_向上, 视窗.按键_向右, 视窗.按键_向下) == (37, 38, 39, 40)
    assert (视窗.按键_小回车, 视窗.按键_停止, 视窗.按键_搜餐) == (108, 179, 171)


def test_坐标键码(视窗):
    接口 = 视窗.win32api
    接口.GetSystemMetrics.side_effect = [1920, 1080]
    接口.GetCursorPos.return_value = (10, 20)
    assert (视窗.取屏幕宽度(), 视窗.取屏幕高度()) == (1920, 1080)
    assert 接口.GetSystemMetrics.call_args_list == [call(0), call(1)]
    assert 视窗.取鼠标位置() == (10, 20)
    视窗.鼠标_移动(7, 8)
    接口.SetCursorPos.assert_called_once_with((7, 8))
    视窗.鼠标_点击()
    视窗.鼠标_点击(2, 1)
    视窗.鼠标_点击(2, 2)
    assert [操作.args[0] for 操作 in 接口.mouse_event.call_args_list] == [2, 4, 8, 16]
    视窗.win32con.KEYEVENTF_KEYUP = 2
    for 类型 in (0, 1, 2):
        视窗.键盘_点击(视窗.按键_A, 类型)
    assert 接口.keybd_event.call_args_list == [call(65, 0, 0, 0), call(65, 0, 2, 0)] * 2


def test_模拟文件与系统接口(视窗):
    接口 = 视窗.win32api
    assert 视窗.系统_取Python目录() == str(Path(sys.executable).parent) + os.sep
    for 方法, 标记 in [
        (视窗.文件_置隐藏Ex, "HIDDEN"),
        (视窗.文件_置只读Ex, "READONLY"),
        (视窗.文件_置系统文件Ex, "SYSTEM"),
        (视窗.文件_置正常Ex, "NORMAL"),
    ]:
        assert 方法("样例")
        接口.SetFileAttributes.assert_called_with(
            "样例", getattr(视窗.win32con, "FILE_ATTRIBUTE_" + 标记)
        )
    assert 视窗.系统_建立关联文件(".abc", "示例.exe")
    assert 接口.RegSetValue.call_args_list[0].args[1] == ".abc"
    接口.ShellExecute.return_value = 33
    assert 视窗.运行程序("测试 文件") == 33
    接口.ShellExecute.assert_called_once_with(1, "open", "测试 文件", "", "", True)
    调用 = 视窗.subprocess.run
    调用.return_value.returncode = 1
    assert not 视窗.宽带_拨号("连接名", "模拟", "模拟")
    调用.return_value.returncode = 0
    assert 视窗.宽带_断开("连接名")
    assert 调用.call_args.args[0] == ["rasdial", "连接名", "/disconnect"]


def test_窗口依赖和平台提示(monkeypatch):
    monkeypatch.setitem(sys.modules, "pygetwindow", None)
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[automation\]") as 错误:
        窗口操作()
    assert 错误.value.name == "pygetwindow"
    导入 = Mock(
        side_effect=[NotImplementedError("unsupported"), ModuleNotFoundError(name="pyrect")]
    )
    monkeypatch.setattr("pyefun.模块.窗口操作._导入模块", 导入)
    with pytest.raises(NotImplementedError, match="Windows"):
        窗口操作()
    with pytest.raises(ModuleNotFoundError) as 错误:
        窗口操作()
    assert 错误.value.name == "pyrect"


def test_窗口后端仅支持标题列表(monkeypatch):
    后端 = Mock(spec=["getAllTitles"])
    后端.getAllTitles.return_value = ["测试"]
    monkeypatch.setitem(sys.modules, "pygetwindow", 后端)
    实例 = 窗口操作()
    assert 实例.获取所有窗口标题() == ["测试"]
    with pytest.raises(NotImplementedError, match="getWindowsWithTitle"):
        实例.获取窗口("测试")
    with pytest.raises(NotImplementedError, match="getAllWindows"):
        实例.获取所有窗口句柄()


def test_按标题查找(monkeypatch):
    后端 = Mock()
    monkeypatch.setitem(sys.modules, "pygetwindow", 后端)
    后端.getWindowsWithTitle.side_effect = [[5, 7], []]
    后端.getAllTitles.return_value = ["一", "二"]
    后端.getAllWindows.return_value = [5, 7]
    操作 = 窗口操作()
    assert 操作.获取窗口("一") == 5
    assert 操作.获取窗口("未找到") is False
    assert 操作.获取所有窗口标题() == ["一", "二"]
    assert 操作.获取所有窗口句柄() == [5, 7]


@pytest.fixture
def 模拟桌面(monkeypatch):
    后端 = Mock()
    后端.ImageNotFoundException = LookupError
    monkeypatch.setitem(sys.modules, "pyautogui", 后端)
    return 自动化模块(), 后端


def test_图像查找(模拟桌面, 视窗, monkeypatch):
    桌面, 后端 = 模拟桌面
    后端.size.return_value = (50, 30)
    assert 桌面.当前屏幕分辨率() == (50, 30)
    桌面.设置保护措施(0.2)
    assert 后端.FAILSAFE and 后端.PAUSE == 0.2
    方框 = (10, 12, 6, 8)
    后端.locateOnScreen.side_effect = [方框, 方框, LookupError(), LookupError()]
    assert 桌面.找图("a") == 桌面.找图灰度模式("a") == 方框
    后端.locateOnScreen.assert_called_with("a", grayscale=True)
    assert 桌面.找图("b") is False and 桌面.找图灰度模式("b") is False
    后端.locateAllOnScreen.side_effect = [[方框], LookupError()]
    assert 桌面.找图所有("a") == [方框]
    assert 桌面.找图所有("b") is False
    后端.center.return_value = (13, 16)
    后端.locateCenterOnScreen.side_effect = [(13, 16), LookupError()]
    assert 桌面.找图_中心点坐标("a") == 桌面.获取中心点位置(方框) == (13, 16)
    assert 桌面.找图_中心点坐标("b") is False
    视窗.win32gui.GetWindowRect.return_value = (10, 12, 16, 20)
    assert 桌面.获取窗口找字区域(9) == 方框
    后端.position.return_value = (1, 2)
    后端.screenshot.return_value.getpixel.return_value = (3, 4, 5)
    assert 桌面.获取当前鼠标位置颜色() == (3, 4, 5)
    后端.screenshot.return_value.getpixel.assert_called_once_with((1, 2))
    模型 = Mock()
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", 模型)
    模型.RapidOCR.return_value.return_value = (None, 0.2)
    assert 桌面.ocr(b"") == ([], [])
    模型.RapidOCR.return_value.return_value = ([([], "确认收货", 0.99)], 0.1)
    assert 桌面.ocr("回执.png") == ([[]], [("确认收货", 0.99)])
    模型.RapidOCR.assert_called_once_with(intra_op_num_threads=1, inter_op_num_threads=1)


def test_桌面操作转发(模拟桌面, monkeypatch):
    桌面, 后端 = 模拟桌面
    桌面.鼠标移动(1, 2, 0.5)
    桌面.鼠标拖动(4, 5, 1, "right")
    桌面.鼠标点击(1, 2)
    桌面.鼠标右击(1, 2)
    桌面.鼠标双击(1, 2)
    桌面.鼠标三击(1, 2)
    桌面.鼠标左键按下(1, 2)
    桌面.鼠标左键弹起(1, 2)
    桌面.鼠标右键按下(1, 2)
    桌面.鼠标右键弹起(1, 2)
    桌面.鼠标滚轮向上(3, 4)
    桌面.鼠标滚轮向下(3, 4)
    桌面.鼠标滚轮向左(3, 4)
    桌面.鼠标滚轮向右(3, 4)
    assert 后端.method_calls == [
        call.moveTo(1, 2, duration=0.5),
        call.dragTo(4, 5, 1, button="right"),
        call.click(1, 2),
        call.rightClick(1, 2),
        call.doubleClick(1, 2),
        call.tripleClick(1, 2),
        call.mouseDown(1, 2),
        call.mouseUp(1, 2),
        call.mouseDown(1, 2, button="right"),
        call.mouseUp(1, 2, button="right"),
        call.scroll(3, x=4),
        call.scroll(-3, x=4),
        call.hscroll(-3, x=4),
        call.hscroll(3, x=4),
    ]
    后端.reset_mock()
    粘贴板 = Mock()
    monkeypatch.setitem(sys.modules, "pyperclip", 粘贴板)
    桌面.键盘输入文字("a")
    桌面.键盘按下("a")
    桌面.键盘弹起("a")
    桌面.键盘按下并弹起("a")
    桌面.键盘按下热键("shift", "a")
    桌面.粘贴("a")
    桌面.可视化工具()
    assert 后端.method_calls == [
        call.typewrite("a", interval=0),
        call.keyDown("a"),
        call.keyUp("a"),
        call.press("a"),
        call.hotkey("shift", "a"),
        call.hotkey("ctrl", "v"),
        call.mouseInfo(),
    ]
    粘贴板.copy.assert_called_once_with("a")


def test_对话框(模拟桌面):
    桌面, 后端 = 模拟桌面
    后端.alert.return_value = "确定"
    后端.confirm.return_value = "取消"
    后端.prompt.return_value = "输入"
    后端.password.return_value = None
    后端.getWindowsWithTitle.return_value = [11]
    assert 桌面.弹窗提示框("提示") == "确定"
    assert 桌面.弹窗确认框("确认") == "取消"
    assert 桌面.弹窗输入框("问题") == "输入"
    assert 桌面.弹出密码输入框("内容", "标题") is None
    后端.password.assert_called_once_with(text="内容", title="标题", default="", mask="*")
    assert 桌面.获取窗口句柄("标题") == [11]


def test_鼠标动作完整覆盖按下和弹起并拒绝不可哈希的参数(视窗):
    事件 = 视窗.win32api.mouse_event
    for 按键, 按下, 释放 in [(0, 2, 4), (1, 32, 64), (2, 8, 16), (3, 2, 4)]:
        for 类型 in (0, 1, 2, -1, 1.0):
            事件.reset_mock()
            视窗.鼠标_点击(按键, 类型)
            预期 = [按下, 释放]
            if 按键 != 3 and 类型 in (1, 2):
                预期 = [预期[int(类型) - 1]]
            assert 事件.call_args_list == [call(码, 0, 0, 0, 0) for 码 in 预期]
    for 按键, 类型 in ((3, []), ([], 1), (1, {})):
        事件.reset_mock()
        assert 视窗.鼠标_点击(按键, 类型) is False
        事件.assert_not_called()


def test_连续截图只保留最新区域且失败后能重试(模拟桌面, tmp_path):
    图像 = pytest.importorskip("PIL.Image")
    桌面, 后端 = 模拟桌面
    路径 = tmp_path / "收货单 12月.png"
    区域 = (10, 12, 6, 8)
    颜色 = "blue"

    def 截屏(文件名=None, *, region=None):
        屏幕 = 图像.new("RGB", (50, 30), 颜色)
        if 文件名:
            # 部分后端对已有路径自动改名，另一些先保存整屏、再返回裁剪图。
            保存 = Path(文件名)
            屏幕.save(保存.with_stem(保存.stem + "_000") if 保存.exists() else 保存)
        if 颜色 == "red":
            raise OSError("截屏失败")
        if region is None:
            return 屏幕
        assert region == 区域
        return 屏幕.crop((10, 12, 16, 20))

    后端.screenshot.side_effect = 截屏
    桌面.截图全屏(str(路径))
    with 图像.open(路径) as 整屏:
        assert 整屏.size == (50, 30)
    颜色 = "green"
    桌面.截图(str(路径), 区域)
    with 图像.open(路径) as 局部:
        assert 局部.size == (6, 8)
        assert 局部.getpixel((0, 0)) == (0, 128, 0)
    已保存 = 路径.read_bytes()
    后端.screenshot.side_effect = lambda *a, **kw: 图像.new("RGB", (50, 30))
    with pytest.raises(OSError, match="截图尺寸"):
        桌面.截图(str(路径), 区域)
    assert 路径.read_bytes() == 已保存
    后端.screenshot.side_effect = 截屏
    颜色 = "red"
    for 截取 in (桌面.截图全屏, 桌面.截图):
        with pytest.raises(OSError, match="截屏失败"):
            截取(str(路径))
        assert 路径.read_bytes() == 已保存
    颜色 = "white"
    桌面.截图全屏(str(路径))
    with 图像.open(路径) as 最新:
        assert 最新.size == (50, 30) and 最新.getpixel((0, 0)) == (255, 255, 255)
    assert list(tmp_path.iterdir()) == [路径]


def test_区域截图处理同名文件与链接(模拟桌面, tmp_path):
    图像 = pytest.importorskip("PIL.Image")
    桌面, 后端 = 模拟桌面
    目标 = tmp_path / "screen.png"
    入口 = tmp_path / "链接.png"
    目标.write_bytes(b"before")
    try:
        入口.symlink_to(目标)
    except OSError:
        pytest.skip("此环境不支持创建符号链接")
    后端.screenshot.return_value = 图像.new("RGB", (6, 8))
    桌面.截图(str(入口), (1, 2, 6, 8))
    assert 入口.is_symlink()
    with 图像.open(目标) as 结果:
        assert 结果.size == (6, 8)
    assert not Path(后端.screenshot.call_args.args[0]).exists()
