"""使用 PyAutoGUI 控制本机图形桌面，主动调用时才读取屏幕或发送输入。

需要 `pyefun[automation]` 和图形桌面。识别文字还需 `pyefun[ocr]`。
"""

from __future__ import annotations

from collections.abc import Callable as _Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from pyefun.核心支持库._安全写入 import _安全覆盖


class 自动化模块:
    """桌面自动化操作，坐标按像素计算，时间单位为秒。"""

    _ocr = None

    def __init__(self) -> None:
        """加载 PyAutoGUI。请在有权限控制键盘和鼠标的图形会话中使用。"""
        import pyautogui

        self._gui = pyautogui

    def 设置保护措施(self, 每一步延迟: float = 2.5) -> None:
        """设置每步延时，并启用移动鼠标到屏幕角落的紧急停止机制。

        Args:
            每一步延迟: 每次 PyAutoGUI 操作后的暂停秒数，会影响当前进程的其他 PyAutoGUI 调用。
        """
        self._gui.PAUSE = 每一步延迟
        self._gui.FAILSAFE = True

    def 当前屏幕分辨率(self) -> tuple[int, int]:
        """返回主屏幕宽度和高度。"""
        return self._gui.size()

    def _查图(self, 查找: _Callable, 图片路径: str, **选项: bool) -> Any:
        """仅处理底层立即报告的未找到异常，不提前消耗多结果迭代器。"""
        try:
            return 查找(图片路径, **选项)
        except self._gui.ImageNotFoundException:
            return False

    def 找图(self, 图片路径: str) -> Any:
        """查找首个匹配的图像区域，未找到时返回 False。

        Args:
            图片路径: 用于在屏幕上匹配的本地图片路径。

        Returns:
            匹配区域的左边、顶边、宽度和高度，单位为像素。无匹配时返回 False。
        """
        return self._查图(self._gui.locateOnScreen, 图片路径) or False

    def 找图灰度模式(self, 图片路径: str) -> Any:
        """使用灰度图查找首个匹配区域，未找到时返回 False。

        Args:
            图片路径: 用于在屏幕上匹配的本地图片路径。

        Returns:
            匹配区域的左边、顶边、宽度和高度，单位为像素。无匹配时返回 False。
        """
        return self._查图(self._gui.locateOnScreen, 图片路径, grayscale=True) or False

    def 找图所有(self, 图片路径: str) -> Any:
        """返回所有匹配区域的迭代器，创建失败返回 False。

        Args:
            图片路径: 用于在屏幕上匹配的本地图片路径。

        Returns:
            迭代时逐个得到匹配区域。创建时若报告找不到图片则返回 False，遍历时的异常会继续传播。
        """
        return self._查图(self._gui.locateAllOnScreen, 图片路径)

    def 找图_中心点坐标(self, 图片路径: str) -> Any:
        """返回首个匹配区域的中心点，未找到时返回 False。

        Args:
            图片路径: 用于在屏幕上匹配的本地图片路径。

        Returns:
            中心点的屏幕坐标 `(x, y)`。无匹配时返回 False。
        """
        return self._查图(self._gui.locateCenterOnScreen, 图片路径) or False

    def 获取中心点位置(self, 坐标: tuple[int, int, int, int]) -> tuple[int, int]:
        """按左、上、宽、高计算矩形中心点。

        Args:
            坐标: 按 `(左, 上, 宽, 高)` 排列的四个像素值，宽高表示尺寸。
        """
        return self._gui.center(坐标)

    def 获取当前鼠标位置(self) -> tuple[int, int]:
        """返回当前鼠标坐标。"""
        return self._gui.position()

    def 获取当前鼠标位置颜色(self) -> tuple[int, ...]:
        """返回当前鼠标位置的像素颜色分量。"""
        return self._gui.screenshot().getpixel(self.获取当前鼠标位置())

    def 截图全屏(self, 图片保存路径: str) -> None:
        """将整个屏幕保存到指定图片。

        Args:
            图片保存路径: 截图的本地保存路径，包含图片扩展名。已有文件可能被覆盖。
        """
        with _安全覆盖(图片保存路径) as 暂存:
            self._gui.screenshot(str(暂存))

    def 检查指定位置的像素值(
        self, x: int, y: int, 颜色值: tuple[int, int, int] = (255, 255, 245), 误差值: int = 10
    ) -> bool:
        """判断像素的 RGB 分量是否在允许误差内。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
            颜色值: 期望的红、绿、蓝三个通道值，每项范围为 0 到 255。
            误差值: 每个通道允许的最大绝对差，设为 0 表示精确匹配。
        """
        return self._gui.pixelMatchesColor(x, y, 颜色值, tolerance=误差值)

    def 截图(
        self, 图片保存路径: str, 截屏区域: tuple[int, int, int, int] = (0, 0, 100, 100)
    ) -> None:
        """按左、上、宽、高截取指定区域并保存。

        Args:
            图片保存路径: 截图的本地保存路径，包含图片扩展名。已有文件可能被覆盖。
            截屏区域: 按 `(左, 上, 宽, 高)` 指定的屏幕区域，单位为像素。

        Raises:
            OSError: 返回的图片尺寸与指定区域不符，或保存失败。已有普通文件保持不变。
        """
        if 截屏区域 is None:
            return self.截图全屏(图片保存路径)
        # 有些后端先将整屏写入文件，再返回裁剪图。只提交返回的区域，底稿单独清理。
        with _安全覆盖(图片保存路径) as 暂存, TemporaryDirectory() as 目录:
            with self._gui.screenshot(str(Path(目录) / "screen.png"), region=截屏区域) as 图片:
                if 图片.size != tuple(截屏区域[2:]):
                    raise OSError("截图尺寸与指定区域不符")
                图片.save(暂存)

    def 鼠标移动(self, x: int, y: int, 时间: float = 0) -> None:
        """在指定秒数内移动到坐标。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
            时间: 完成移动所用的秒数，0 表示立即移动。
        """
        self._gui.moveTo(x, y, duration=时间)

    def 鼠标拖动(self, x: int, y: int, 时间: float = 0, 按键: str = "left") -> None:
        """使用指定鼠标键拖动到坐标。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
            时间: 完成移动所用的秒数，0 表示立即移动。
            按键: 拖动时按住的鼠标键，如 `left`、`middle` 或 `right`。
        """
        self._gui.dragTo(x, y, 时间, button=按键)

    def 鼠标点击(self, x: int, y: int) -> None:
        """单击指定坐标。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
        """
        self._gui.click(x, y)

    def 鼠标右击(self, x: int, y: int) -> None:
        """在指定坐标单击右键。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
        """
        self._gui.rightClick(x, y)

    def 鼠标双击(self, x: int, y: int) -> None:
        """双击指定坐标。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
        """
        self._gui.doubleClick(x, y)

    def 鼠标三击(self, x: int, y: int) -> None:
        """连续点击指定坐标三次。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
        """
        self._gui.tripleClick(x, y)

    def 鼠标左键按下(self, x: int, y: int) -> None:
        """在指定位置按住鼠标左键。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
        """
        self._gui.mouseDown(x, y)

    def 鼠标左键弹起(self, x: int, y: int) -> None:
        """在指定位置释放鼠标左键。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
        """
        self._gui.mouseUp(x, y)

    def 鼠标右键按下(self, x: int, y: int) -> None:
        """在指定位置按住鼠标右键。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
        """
        self._gui.mouseDown(x, y, button="right")

    def 鼠标右键弹起(self, x: int, y: int) -> None:
        """在指定位置释放鼠标右键。

        Args:
            x: 距屏幕左边缘的水平像素数，向右增大。
            y: 距屏幕上边缘的垂直像素数，向下增大。
        """
        self._gui.mouseUp(x, y, button="right")

    def 鼠标滚轮向下(self, x: int, y: int) -> None:
        """在横坐标 y 处向下滚动 x 个刻度，保留旧参数名。

        Args:
            x: 滚动刻度数。取绝对值，方向由方法名决定。
            y: 滚动位置的屏幕横坐标，单位为像素。纵坐标保持不变。
        """
        self._gui.scroll(-abs(x), x=y)

    def 鼠标滚轮向上(self, x: int, y: int) -> None:
        """在横坐标 y 处向上滚动 x 个刻度。

        Args:
            x: 滚动刻度数。取绝对值，方向由方法名决定。
            y: 滚动位置的屏幕横坐标，单位为像素。纵坐标保持不变。
        """
        self._gui.scroll(abs(x), x=y)

    def 鼠标滚轮向左(self, x: int, y: int) -> None:
        """在横坐标 y 处向左滚动 x 个刻度，需平台支持。

        Args:
            x: 滚动刻度数。取绝对值，方向由方法名决定。
            y: 滚动位置的屏幕横坐标，单位为像素。纵坐标保持不变。
        """
        self._gui.hscroll(-abs(x), x=y)

    def 鼠标滚轮向右(self, x: int, y: int) -> None:
        """在横坐标 y 处向右滚动 x 个刻度，需平台支持。

        Args:
            x: 滚动刻度数。取绝对值，方向由方法名决定。
            y: 滚动位置的屏幕横坐标，单位为像素。纵坐标保持不变。
        """
        self._gui.hscroll(abs(x), x=y)

    def 键盘输入文字(self, 内容: str, 时间: float = 0) -> None:
        """模拟键入文本，时间表示相邻按键的间隔秒数。

        Args:
            内容: 在当前焦点位置逐键输入的字符，受键盘布局限制。中文可考虑使用 `粘贴`。
            时间: 两次按键之间的间隔秒数。
        """
        self._gui.typewrite(内容, interval=时间)

    def 键盘按下(self, 键名: str) -> None:
        """按住指定键。

        Args:
            键名: PyAutoGUI 支持的键名，例如 `enter` 或 `shift`。
        """
        self._gui.keyDown(键名)

    def 键盘弹起(self, 键名: str) -> None:
        """释放指定键。

        Args:
            键名: PyAutoGUI 支持的键名，例如 `enter` 或 `shift`。
        """
        self._gui.keyUp(键名)

    def 键盘按下并弹起(self, 键名: str) -> None:
        """按一次指定键。

        Args:
            键名: PyAutoGUI 支持的键名，例如 `enter` 或 `shift`。
        """
        self._gui.press(键名)

    def 键盘按下热键(self, *args: str, **kwargs: Any) -> None:
        """依次按下组合键并逆序释放。

        Args:
            args: 按下顺序排列的键名，每个键名单独传入。
            kwargs: 转交给 PyAutoGUI 的选项，例如用 `interval` 指定按键间隔秒数。
        """
        self._gui.hotkey(*args, **kwargs)

    def 弹窗提示框(
        self, 内容: str, 标题: str = "提示", 按钮: str | tuple[str, ...] = "确定"
    ) -> str:
        """显示提示并返回点击的按钮文本。

        Args:
            内容: 对话框正文或输入提示。
            标题: 对话框标题栏中显示的文字。
            按钮: 单个确认按钮显示的文字，建议传字符串。
        """
        return self._gui.alert(text=内容, title=标题, button=按钮)

    def 弹窗确认框(
        self, 内容: str, 标题: str = "提示", 按钮: str | tuple[str, ...] = ("确定", "取消")
    ) -> str | None:
        """显示选项并返回选择，取消时可能返回 None。

        Args:
            内容: 对话框正文或输入提示。
            标题: 对话框标题栏中显示的文字。
            按钮: 可选按钮的文字，多个选项用元组按显示顺序列出。
        """
        return self._gui.confirm(内容, title=标题, buttons=按钮)

    def 弹窗输入框(self, 内容: str, 标题: str = "提示") -> str | None:
        """返回用户输入的文本，取消时返回 None。

        Args:
            内容: 对话框正文或输入提示。
            标题: 对话框标题栏中显示的文字。
        """
        return self._gui.prompt(text=内容, title=标题, default="")

    def 弹出密码输入框(self, 内容: str, 标题: str) -> str | None:
        """返回掩码输入框内容，取消时返回 None。

        Args:
            内容: 对话框正文或输入提示。
            标题: 对话框标题栏中显示的文字。
        """
        return self._gui.password(text=内容, title=标题, default="", mask="*")

    def 获取窗口句柄(self, 窗口标题: str = "微信") -> list:
        """返回标题包含指定文本的窗口对象列表。

        Args:
            窗口标题: 窗口标题中应包含的文字。

        Returns:
            列表中的元素是窗口对象。调用需要整数句柄的 Windows 接口时，请先获取 HWND。
        """
        return self._gui.getWindowsWithTitle(窗口标题)

    def 粘贴(self, 内容: str) -> None:
        """覆盖剪贴板并发送 Ctrl+V。

        Args:
            内容: 要写入系统剪贴板并粘贴到当前焦点位置的文本。操作后不会恢复原剪贴板。
        """
        from .剪切板操作 import 置剪辑板文本

        置剪辑板文本(内容)
        self._gui.hotkey("ctrl", "v")

    def 可视化工具(self) -> None:
        """打开 MouseInfo 坐标及颜色查看窗口。"""
        self._gui.mouseInfo()

    def 启用ocr(self) -> None:
        """初始化本地 RapidOCR 引擎。"""
        from rapidocr_onnxruntime import RapidOCR

        from pyefun.人工智能.通用文字识别 import _引擎选项

        self._ocr = RapidOCR(**_引擎选项)

    def ocr(self, 图片地址: str | bytes) -> tuple[list, list]:
        """返回图片中的文字区域和对应的文本、置信度。

        Args:
            图片地址: 本地图片路径或完整的图片文件字节。首次调用时自动加载识别引擎。

        Returns:
            按相同顺序排列的文字框列表和 `(文字, 置信度)` 列表。未识别到文字时两者均为空。
        """
        if self._ocr is None:
            self.启用ocr()
        结果, _ = self._ocr(图片地址)
        self.dt_boxes = [框 for 框, _, _ in 结果 or []]
        self.rec_res = [(文字, 分数) for _, 文字, 分数 in 结果 or []]
        return self.dt_boxes, self.rec_res

    def 获取窗口找字区域(self, 窗口句柄: int) -> tuple[int, int, int, int]:
        """返回 Windows 窗口的左、上、宽、高。

        Args:
            窗口句柄: Windows 窗口的整数句柄 HWND，可通过 `winapi.窗口_取窗口句柄` 获得。

        Returns:
            可直接传给 `找字` 的截图区域，坐标和宽高均以像素计。
        """
        from .winapi import 窗口_取窗口矩形

        左, 上, 右, 下 = 窗口_取窗口矩形(窗口句柄)
        return 左, 上, 右 - 左, 下 - 上

    def 找字(
        self, 字: str, 截图区域: tuple[int, int, int, int] | None = None
    ) -> tuple[int, int] | bool:
        """返回首个精确匹配文字的屏幕中心坐标，无匹配时返回 False。

        Args:
            字: 要查找的完整文字，需与一次识别得到的整段文字完全一致。
            截图区域: 按 `(左, 上, 宽, 高)` 指定的屏幕区域，单位为像素。省略时搜索全屏。

        Returns:
            相对屏幕左上角的 `(x, y)`，已计入截图区域的偏移量。无匹配时返回 False。
        """
        from io import BytesIO

        with BytesIO() as 流:
            self._gui.screenshot(region=截图区域).save(流, format="PNG")
            框列表, 结果 = self.ocr(流.getvalue())
        左, 上 = 截图区域[:2] if 截图区域 else (0, 0)
        for 框, (文字, _) in zip(框列表, 结果):
            if 字 == 文字:
                return 左 + int((框[0][0] + 框[2][0]) / 2), 上 + int((框[0][1] + 框[2][1]) / 2)
        return False
