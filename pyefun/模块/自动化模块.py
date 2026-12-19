"""使用 PyAutoGUI 控制本机图形桌面，主动调用时才读取屏幕或发送输入。"""

from __future__ import annotations

from typing import Any


class 自动化模块:
    """桌面自动化操作，坐标按像素计算，时间单位为秒。"""

    _ocr = None

    def __init__(self) -> None:
        import pyautogui

        self._gui = pyautogui

    def 设置保护措施(self, 每一步延迟: float = 2.5) -> None:
        """设置每步延时，并启用移动鼠标到屏幕角落的紧急停止机制。"""
        self._gui.PAUSE = 每一步延迟
        self._gui.FAILSAFE = True

    def 当前屏幕分辨率(self) -> tuple[int, int]:
        """返回主屏幕宽度和高度。"""
        return self._gui.size()

    def 找图(self, 图片路径: str) -> Any:
        """查找首个匹配的图像区域，未找到时返回 False。"""
        try:
            return self._gui.locateOnScreen(图片路径) or False
        except self._gui.ImageNotFoundException:
            return False

    def 找图灰度模式(self, 图片路径: str) -> Any:
        """使用灰度图查找首个匹配区域，未找到时返回 False。"""
        try:
            return self._gui.locateOnScreen(图片路径, grayscale=True) or False
        except self._gui.ImageNotFoundException:
            return False

    def 找图所有(self, 图片路径: str) -> Any:
        """返回所有匹配区域的迭代器，创建失败返回 False。"""
        try:
            return self._gui.locateAllOnScreen(图片路径)
        except self._gui.ImageNotFoundException:
            return False

    def 找图_中心点坐标(self, 图片路径: str) -> Any:
        """返回首个匹配区域的中心点，未找到时返回 False。"""
        try:
            return self._gui.locateCenterOnScreen(图片路径) or False
        except self._gui.ImageNotFoundException:
            return False

    def 获取中心点位置(self, 坐标: tuple[int, int, int, int]) -> tuple[int, int]:
        """按左、上、宽、高计算矩形中心点。"""
        return self._gui.center(坐标)

    def 获取当前鼠标位置(self) -> tuple[int, int]:
        """返回当前鼠标坐标。"""
        return self._gui.position()

    def 获取当前鼠标位置颜色(self) -> tuple[int, ...]:
        """返回当前鼠标位置的像素颜色分量。"""
        return self._gui.screenshot().getpixel(self.获取当前鼠标位置())

    def 截图全屏(self, 图片保存路径: str) -> None:
        """将整个屏幕保存到指定图片。"""
        self._gui.screenshot(图片保存路径)

    def 检查指定位置的像素值(
        self, x: int, y: int, 颜色值: tuple[int, int, int] = (255, 255, 245), 误差值: int = 10
    ) -> bool:
        """判断像素的 RGB 分量是否在允许误差内。"""
        return self._gui.pixelMatchesColor(x, y, 颜色值, tolerance=误差值)

    def 截图(
        self, 图片保存路径: str, 截屏区域: tuple[int, int, int, int] = (0, 0, 100, 100)
    ) -> None:
        """按左、上、宽、高截取指定区域并保存。"""
        self._gui.screenshot(图片保存路径, region=截屏区域)

    def 鼠标移动(self, x: int, y: int, 时间: float = 0) -> None:
        """在指定秒数内移动到坐标。"""
        self._gui.moveTo(x, y, duration=时间)

    def 鼠标拖动(self, x: int, y: int, 时间: float = 0, 按键: str = "left") -> None:
        """使用指定鼠标键拖动到坐标。"""
        self._gui.dragTo(x, y, 时间, button=按键)

    def 鼠标点击(self, x: int, y: int) -> None:
        """单击指定坐标。"""
        self._gui.click(x, y)

    def 鼠标右击(self, x: int, y: int) -> None:
        """在指定坐标单击右键。"""
        self._gui.rightClick(x, y)

    def 鼠标双击(self, x: int, y: int) -> None:
        """双击指定坐标。"""
        self._gui.doubleClick(x, y)

    def 鼠标三击(self, x: int, y: int) -> None:
        """连续点击指定坐标三次。"""
        self._gui.tripleClick(x, y)

    def 鼠标左键按下(self, x: int, y: int) -> None:
        """在指定位置按住鼠标左键。"""
        self._gui.mouseDown(x, y)

    def 鼠标左键弹起(self, x: int, y: int) -> None:
        """在指定位置释放鼠标左键。"""
        self._gui.mouseUp(x, y)

    def 鼠标右键按下(self, x: int, y: int) -> None:
        """在指定位置按住鼠标右键。"""
        self._gui.mouseDown(x, y, button="right")

    def 鼠标右键弹起(self, x: int, y: int) -> None:
        """在指定位置释放鼠标右键。"""
        self._gui.mouseUp(x, y, button="right")

    def 鼠标滚轮向下(self, x: int, y: int) -> None:
        """在横坐标 y 处向下滚动 x 个刻度，保留旧参数名。"""
        self._gui.scroll(-abs(x), x=y)

    def 鼠标滚轮向上(self, x: int, y: int) -> None:
        """在横坐标 y 处向上滚动 x 个刻度。"""
        self._gui.scroll(abs(x), x=y)

    def 鼠标滚轮向左(self, x: int, y: int) -> None:
        """在横坐标 y 处向左滚动 x 个刻度，需平台支持。"""
        self._gui.hscroll(-abs(x), x=y)

    def 鼠标滚轮向右(self, x: int, y: int) -> None:
        """在横坐标 y 处向右滚动 x 个刻度，需平台支持。"""
        self._gui.hscroll(abs(x), x=y)

    def 键盘输入文字(self, 内容: str, 时间: float = 0) -> None:
        """模拟键入文本，时间表示相邻按键的间隔秒数。"""
        self._gui.typewrite(内容, interval=时间)

    def 键盘按下(self, 键名: str) -> None:
        """按住指定键。"""
        self._gui.keyDown(键名)

    def 键盘弹起(self, 键名: str) -> None:
        """释放指定键。"""
        self._gui.keyUp(键名)

    def 键盘按下并弹起(self, 键名: str) -> None:
        """按一次指定键。"""
        self._gui.press(键名)

    def 键盘按下热键(self, *args: str, **kwargs: Any) -> None:
        """依次按下组合键并逆序释放。"""
        self._gui.hotkey(*args, **kwargs)

    def 弹窗提示框(
        self, 内容: str, 标题: str = "提示", 按钮: str | tuple[str, ...] = "确定"
    ) -> str:
        """显示提示并返回点击的按钮文本。"""
        return self._gui.alert(text=内容, title=标题, button=按钮)

    def 弹窗确认框(
        self, 内容: str, 标题: str = "提示", 按钮: str | tuple[str, ...] = ("确定", "取消")
    ) -> str | None:
        """显示选项并返回选择，取消时可能返回 None。"""
        return self._gui.confirm(内容, title=标题, buttons=按钮)

    def 弹窗输入框(self, 内容: str, 标题: str = "提示") -> str | None:
        """返回用户输入的文本，取消时返回 None。"""
        return self._gui.prompt(text=内容, title=标题, default="")

    def 弹出密码输入框(self, 内容: str, 标题: str) -> str | None:
        """返回掩码输入框内容，取消时返回 None。"""
        return self._gui.password(text=内容, title=标题, default="", mask="*")

    def 获取窗口句柄(self, 窗口标题: str = "微信") -> list:
        """返回标题包含指定文本的窗口对象列表。"""
        return self._gui.getWindowsWithTitle(窗口标题)

    def 粘贴(self, 内容: str) -> None:
        """覆盖剪贴板并发送 Ctrl+V。"""
        from .剪切板操作 import 置剪辑板文本

        置剪辑板文本(内容)
        self._gui.hotkey("ctrl", "v")

    def 可视化工具(self) -> None:
        """打开 MouseInfo 坐标及颜色查看窗口。"""
        self._gui.mouseInfo()

    def 启用ocr(self) -> None:
        """初始化本地 RapidOCR 引擎。"""
        from rapidocr_onnxruntime import RapidOCR

        self._ocr = RapidOCR()

    def ocr(self, 图片地址: str | bytes) -> tuple[list, list]:
        """返回图片中的文字区域和对应的文本、置信度。"""
        if self._ocr is None:
            self.启用ocr()
        结果, _ = self._ocr(图片地址)
        self.dt_boxes = [框 for 框, _, _ in 结果 or []]
        self.rec_res = [(文字, 分数) for _, 文字, 分数 in 结果 or []]
        return self.dt_boxes, self.rec_res

    def 获取窗口找字区域(self, 窗口句柄: int) -> tuple[int, int, int, int]:
        """返回 Windows 窗口的左、上、宽、高。"""
        from .winapi import 窗口_取窗口矩形

        左, 上, 右, 下 = 窗口_取窗口矩形(窗口句柄)
        return 左, 上, 右 - 左, 下 - 上

    def 找字(
        self, 字: str, 截图区域: tuple[int, int, int, int] | None = None
    ) -> tuple[int, int] | bool:
        """返回首个精确匹配文字的屏幕中心坐标，无匹配时返回 False。"""
        from io import BytesIO

        with BytesIO() as 流:
            self._gui.screenshot(region=截图区域).save(流, format="PNG")
            框列表, 结果 = self.ocr(流.getvalue())
        左, 上 = 截图区域[:2] if 截图区域 else (0, 0)
        for 框, (文字, _) in zip(框列表, 结果):
            if 字 == 文字:
                return 左 + int((框[0][0] + 框[2][0]) / 2), 上 + int((框[0][1] + 框[2][1]) / 2)
        return False
