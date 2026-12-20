"""Selenium 4 浏览器、元素操作和键盘常量。

本地使用时需要安装对应的浏览器。启动会话前请准备兼容驱动，或让 Selenium Manager 查找和下载驱动。若驱动抛出异常，除非接口另有说明，异常会传给调用方。
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

import requests
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.alert import Alert
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait

from pyefun.核心支持库._安全写入 import _安全覆盖
from pyefun.核心支持库.磁盘操作 import 读入文本

from .browserUtil import 浏览器_是否就绪, 浏览器_获取本地Firefox

__all__ = [
    "键盘_F1",
    "键盘_F2",
    "键盘_F3",
    "键盘_F4",
    "键盘_F5",
    "键盘_F6",
    "键盘_F7",
    "键盘_F8",
    "键盘_F9",
    "键盘_F10",
    "键盘_F11",
    "键盘_F12",
    "键盘_META",
    "键盘_COMMAND",
    "键盘_ESCAPE",
    "键盘_SPACE",
    "键盘_PAUSE",
    "键盘_向左",
    "键盘_向上",
    "键盘_向右",
    "键盘_向下",
    "键盘_INSERT",
    "键盘_DELETE",
    "键盘_PAGE_UP",
    "键盘_PAGE_DOWN",
    "键盘_END",
    "键盘_HOME",
    "键盘_ALT",
    "键盘_CTRL",
    "键盘_退格",
    "键盘_空格",
    "键盘_TAB",
    "键盘_ESC",
    "键盘_回车",
    "键盘_SHIFT",
    "浏览器类",
    "浏览器元素操作",
    "下载文件",
    "浏览器初始化本地环境",
]

键盘_F1 = "\ue031"
键盘_F2 = "\ue032"
键盘_F3 = "\ue033"
键盘_F4 = "\ue034"
键盘_F5 = "\ue035"
键盘_F6 = "\ue036"
键盘_F7 = "\ue037"
键盘_F8 = "\ue038"
键盘_F9 = "\ue039"
键盘_F10 = "\ue03a"
键盘_F11 = "\ue03b"
键盘_F12 = "\ue03c"
键盘_META = "\ue03d"
键盘_COMMAND = "\ue03d"
键盘_ESCAPE = "\ue00c"
键盘_SPACE = "\ue00d"
键盘_PAUSE = "\ue00b"
键盘_向左 = "\ue012"
键盘_向上 = "\ue013"
键盘_向右 = "\ue014"
键盘_向下 = "\ue015"
键盘_INSERT = "\ue016"
键盘_DELETE = "\ue017"
键盘_PAGE_UP = "\ue00e"
键盘_PAGE_DOWN = "\ue00f"
键盘_END = "\ue010"
键盘_HOME = "\ue011"
键盘_ALT = "\ue00a"
键盘_CTRL = "\ue009"
键盘_退格 = "\ue003"
键盘_空格 = "\ue00d"
键盘_TAB = "\ue004"
键盘_ESC = "\ue00c"
键盘_回车 = "\ue007"
键盘_SHIFT = "\ue008"

_定位方式 = (
    By.CSS_SELECTOR,
    By.ID,
    By.NAME,
    By.LINK_TEXT,
    By.XPATH,
    By.CLASS_NAME,
    By.TAG_NAME,
    By.PARTIAL_LINK_TEXT,
)


def _取元素列表(驱动: WebDriver, 方式: str, 值: str) -> list[浏览器元素操作]:
    """按驱动返回的顺序包装全部匹配项。按 ID 取首项的接口单独处理。"""
    return [浏览器元素操作(驱动, 元素) for 元素 in 驱动.find_elements(方式, 值)]


def _滚动到边缘(驱动: WebDriver, 属性: Literal["scrollLeft", "scrollTop"], 位置: int) -> bool:
    """只调整指定方向的滚动位置，保留另一方向的偏移。"""
    驱动.execute_script(f"var q=document.documentElement.{属性}={位置}")
    return True


def 下载文件(url: str, save_file_path: str | Path | None = None) -> str | Path | None:
    """将文件下载到本地，传输成功后才替换同名文件。

    Args:
        url: 要下载的 HTTP 或 HTTPS 文件地址。
        save_file_path: 保存文件的完整路径，父目录须已存在。省略时使用 URL 路径的最后一段，保存到当前目录。

    Returns:
        成功时返回保存路径。网络请求或 HTTP 状态出错时返回 None。

    Raises:
        ValueError: 没有指定保存路径，也无法从 URL 取得文件名。
        OSError: 无法打开或写入目标文件。
    """
    if not save_file_path:
        save_file_path = Path(urlsplit(url).path).name
        if not save_file_path:
            raise ValueError("请指定下载文件名")
    try:
        with requests.get(url, stream=True, timeout=30) as response:
            response.raise_for_status()
            with _安全覆盖(save_file_path) as 暂存, 暂存.open("wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
        return save_file_path
    except requests.RequestException:
        return None


def 浏览器初始化本地环境() -> str | None:
    """返回 PATH 中的 chromedriver，未找到时返回 None，启动时交由 Selenium Manager 处理。"""
    return shutil.which("chromedriver")


class 浏览器类:
    """管理一个 WebDriver 会话。先启动本地或远程浏览器，使用后调用 `退出()` 释放会话。"""

    def 远程浏览器是否就绪(self, 远程浏览器地址: str = "http://127.0.0.1:4444/wd/hub") -> bool:
        """检查远程节点是否可用，节点未就绪或请求失败时返回 False。

        Args:
            远程浏览器地址: Selenium 服务的根地址。调用时会追加 `/status`，请求超时设为 5 秒。
        """
        return 浏览器_是否就绪(远程浏览器地址)

    def 获取远程chrome(self, server_url: str = "http://127.0.0.1:4444/wd/hub") -> WebDriver:
        """用无头模式启动远程 Chrome。

        Args:
            server_url: 远程 WebDriver 服务的完整地址，默认连接本机 4444 端口的 `/wd/hub`。
        """
        options = webdriver.ChromeOptions()
        options.add_argument("--headless")
        self.浏览器 = webdriver.Remote(command_executor=server_url, options=options)
        return self.浏览器

    def 获取本地chrome(
        self, 驱动路径: str = "chromedriver", chrome_options: webdriver.ChromeOptions | None = None
    ) -> WebDriver:
        """按驱动路径和浏览器选项创建会话。

        Args:
            驱动路径: ChromeDriver 可执行文件路径。默认先在 PATH 中查找，找不到时由 Selenium Manager 处理。
            chrome_options: 已配置的 `webdriver.ChromeOptions` 实例，省略时使用默认选项。
        """
        path = shutil.which(驱动路径) if 驱动路径 == "chromedriver" else 驱动路径
        self.浏览器 = webdriver.Chrome(
            service=Service(path), options=chrome_options or webdriver.ChromeOptions()
        )
        return self.浏览器

    def 获取本地Firefox(self) -> WebDriver:
        """创建本地无头 Firefox 会话。"""
        self.浏览器 = 浏览器_获取本地Firefox()
        return self.浏览器

    def 打开chrome(
        self,
        驱动路径: str = "chromedriver",
        无痕模式: bool = True,
        无头模式: bool = False,
        隐藏自动化提示: bool = True,
        隐藏滚动条: bool = False,
        禁止加载图片: bool = False,
        禁用插件: bool = False,
        禁止Javascript: bool = False,
        禁用JAVA: bool = False,
        禁止密码保存提示: bool = True,
        禁用弹窗: bool = False,
        禁止策略化: bool = False,
        初始运行: bool = False,
        沙盒运行: bool = True,
        user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36",
        代理: str = "",
        编码: str = "lang=zh_CN.UTF-8",
        禁止使用GPU: bool = False,
        谷歌浏览器路径: str = "",
        谷歌浏览器数据目录: str = "",
    ) -> bool:
        """配置并启动本地 Chrome，将新会话保存到当前实例。

        Args:
            驱动路径: ChromeDriver 可执行文件路径。默认先在 PATH 中查找，找不到时由 Selenium Manager 处理。
            无痕模式: 是否创建无痕窗口，避免沿用普通窗口的登录状态。
            无头模式: 是否在没有可见窗口的情况下运行浏览器。
            隐藏自动化提示: 是否请求关闭自动化提示栏，显示效果由浏览器版本决定。
            隐藏滚动条: 是否隐藏页面滚动条。
            禁止加载图片: 是否通过浏览器首选项阻止图片加载。
            禁用插件: 是否向 Chrome 请求停用插件。
            禁止Javascript: 是否禁止网页执行 JavaScript，依赖脚本的页面可能无法正常使用。
            禁用JAVA: 保留旧版 Java 插件开关，现代 Chrome 已移除该插件。
            禁止密码保存提示: 是否停用密码管理器及保存密码的提示。
            禁用弹窗: 是否拦截自动弹出的新窗口，不影响网页内的对话框。
            禁止策略化: 兼容旧版 Chrome 的信息栏开关，具体效果取决于浏览器版本。
            初始运行: 是否请求显示首次运行向导，具体界面取决于浏览器版本和运行模式。
            沙盒运行: 是否启用 Chrome 沙盒。关闭会降低隔离保护，建议保留默认值。
            user_agent: 浏览器请求使用的 User-Agent。传空串可沿用浏览器本身的设置。
            代理: HTTP 代理的主机名和端口，格式为 `主机:端口`。留空时不设置代理参数。
            编码: Chrome 启动参数，默认 `lang=zh_CN.UTF-8`，用于指定语言偏好。
            禁止使用GPU: 是否请求停用 GPU 加速。
            谷歌浏览器路径: Chrome 浏览器本身的可执行文件路径，可用于指定非标准安装位置。
            谷歌浏览器数据目录: 浏览器读写用户数据的目录。建议使用独立目录，避免与日常浏览器共享配置。

        Returns:
            驱动成功启动后返回 True。可通过当前实例的 `浏览器` 属性访问 WebDriver。

        Raises:
            WebDriverException: 驱动或浏览器不可用，或无法按给定配置创建会话。
        """
        chrome_options = webdriver.ChromeOptions()
        排除开关 = []
        首选项 = {}

        def 添加开关(启用: bool, 参数: str) -> None:
            if 启用:
                chrome_options.add_argument(参数)

        添加开关(无痕模式, "--incognito")
        添加开关(无头模式, "--headless")
        if 隐藏自动化提示:
            排除开关.append("enable-automation")
        添加开关(隐藏滚动条, "--hide-scrollbars")
        if 禁止加载图片:
            首选项["profile.managed_default_content_settings.images"] = 2
        添加开关(禁用插件, "--disable-plugins")
        if 禁止Javascript:
            首选项["profile.managed_default_content_settings.javascript"] = 2
        if 禁止密码保存提示:
            首选项["credentials_enable_service"] = False
            首选项["profile.password_manager_enabled"] = False
        添加开关(禁止策略化, "--disable-infobars")
        if 禁用弹窗:
            # ChromeDriver 默认关闭弹窗拦截，须同时排除其启动参数。
            排除开关.append("disable-popup-blocking")
            首选项["profile.default_content_setting_values.popups"] = 2
        添加开关(禁用JAVA, "--disable-java")
        添加开关(not 沙盒运行, "--no-sandbox")
        if user_agent:
            chrome_options.add_argument("--user-agent=" + user_agent)
        if 编码:
            chrome_options.add_argument("--" + 编码.lstrip("-"))
        添加开关(禁止使用GPU, "--disable-gpu")
        if 代理:
            chrome_options.add_argument("--proxy-server=http://" + 代理)
        if 谷歌浏览器路径:
            chrome_options.binary_location = 谷歌浏览器路径
        if 初始运行:
            排除开关.append("no-first-run")
            chrome_options.add_argument("--force-first-run")
        if 谷歌浏览器数据目录:
            chrome_options.add_argument("--user-data-dir=" + 谷歌浏览器数据目录)
        if 排除开关:
            chrome_options.add_experimental_option("excludeSwitches", 排除开关)
        if 首选项:
            chrome_options.add_experimental_option("prefs", 首选项)
        self.获取本地chrome(驱动路径, chrome_options)
        return True

    def 隐藏特征(self) -> None:
        """兼容原有 Chrome 专用接口。"""
        folder = os.path.dirname(os.path.abspath(__file__))
        stealth = os.path.join(folder, "stealth.min.js")
        js = 读入文本(stealth)
        self.浏览器.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": js})

    def 下载隐藏特征文件(self) -> None:
        """旧版脚本资源下载入口。"""
        folder = os.path.dirname(os.path.abspath(__file__))
        stealth = os.path.join(folder, "stealth.min.js")
        下载文件(
            "https://raw.githubusercontent.com/requireCool/stealth.min.js/main/stealth.min.js",
            stealth,
        )

    def 浏览网页(self, URL地址: str, 隐藏Navigator: bool = True) -> bool:
        """在当前窗口打开指定网址。

        Args:
            URL地址: 要在当前窗口打开的完整网址。
            隐藏Navigator: 旧版兼容选项，控制是否在页面加载后修改 Navigator 属性。
        """
        self.浏览器.get(URL地址)
        if 隐藏Navigator:
            script = "Object.defineProperty(navigator,'webdriver',{get: ()=> false,});"
            self.浏览器.execute_script(script)
        return True

    def 等待元素加载(self, By元素类型: int = 0, 元素名称: str = "", 等待秒数: float = 60) -> bool:
        """等待指定元素出现在当前文档中。

        Args:
            By元素类型: 定位编号。0 为 CSS，1 为 ID，2 为 name，3 为完整链接文字，4 为 XPath，5 为类名，6 为标签名，7 为部分链接文字。
            元素名称: 与定位方式对应的值，例如按 CSS 定位时可填 `button.submit`。
            等待秒数: 最长等待秒数。检测到元素存在后立即返回，无需等待其可见。

        Returns:
            找到元素返回 True，等待超时返回 False。

        Raises:
            ValueError: 定位编号不在 0 到 7 之间。
        """
        # 按值匹配编号，避免负数被解释为从末尾倒数的下标。
        for 编号, 方式 in enumerate(_定位方式):
            if By元素类型 == 编号:
                break
        else:
            raise ValueError("元素类型应在 0 到 7 之间")
        try:
            WebDriverWait(self.浏览器, 等待秒数).until(
                EC.presence_of_element_located((方式, 元素名称))
            )
            return True
        except TimeoutException:
            return False

    def 等待元素显示(self, 等待时间: float = 5, className: str = "") -> bool:
        """等待指定类名的元素可见，超时返回 False。

        Args:
            等待时间: 等待元素可见的最长秒数，每隔约 0.5 秒检查一次。
            className: 元素的单个类名，例如 `result`，不带前导点。
        """
        try:
            WebDriverWait(self.浏览器, 等待时间, 0.5, ignored_exceptions=(TimeoutException,)).until(
                EC.visibility_of_element_located((By.CLASS_NAME, className))
            )
        except TimeoutException:
            return False
        return True

    def 取页面标题(self) -> str:
        """读取当前页面标题。"""
        return self.浏览器.title

    def 取页面链接(self) -> str:
        """读取当前页面 URL。"""
        return self.浏览器.current_url

    def 取页面源码(self) -> str:
        """读取当前页面的 HTML。"""
        return self.浏览器.page_source

    def 关闭当前页面(self) -> bool:
        """关闭当前窗口或标签页。关闭最后一个窗口时会结束会话。"""
        self.浏览器.close()
        return True

    def 退出(self) -> bool:
        """关闭全部窗口并结束当前 WebDriver 会话。"""
        self.浏览器.quit()
        return True

    def 全屏(self) -> bool:
        """让当前浏览器窗口进入全屏模式。"""
        self.浏览器.fullscreen_window()
        return True

    def 置浏览器宽度高度(self, 宽度: int | None, 高度: int | None) -> bool:
        """按像素设置窗口尺寸。

        Args:
            宽度: 窗口外框的目标宽度，单位为像素。
            高度: 窗口外框的目标高度，单位为像素。

        Raises:
            TypeError: Selenium 需要整数宽高，传入 None 时无法转换。
        """
        self.浏览器.set_window_size(宽度, 高度)
        return True

    def 后退(self) -> bool:
        """回到浏览历史中的上一页。"""
        self.浏览器.back()
        return True

    def 前进(self) -> bool:
        """前往浏览历史中的下一页。"""
        self.浏览器.forward()
        return True

    def 刷新页面(self) -> bool:
        """重新加载当前页面。"""
        self.浏览器.refresh()
        return True

    def 进入Frame页面(self, Frame标识: str | int | WebElement) -> bool:
        """将后续查找和操作切换到指定的 frame 或 iframe。

        Args:
            Frame标识: 框架元素的 id、name、从 0 开始的序号，或定位到的原生 WebElement。

        Raises:
            NoSuchFrameException: 在当前文档中找不到目标框架。
        """
        self.浏览器.switch_to.frame(Frame标识)
        return True

    def 置最外层Frame框架(self) -> None:
        """切换到顶层文档。"""
        self.浏览器.switch_to.default_content()

    def 置上一层Frame框架(self) -> None:
        """切换到父框架。"""
        self.浏览器.switch_to.parent_frame()

    def 退出Frame页面(self) -> bool:
        """切换回顶层文档并返回 True。"""
        self.浏览器.switch_to.default_content()
        return True

    def 取所有页面句柄(self) -> list[str]:
        """列出当前会话中所有窗口和标签页的句柄。"""
        return self.浏览器.window_handles

    def 取当前页面句柄(self) -> str:
        """返回当前窗口或标签页的句柄。"""
        return self.浏览器.current_window_handle

    def 切换页面(self, 页面句柄: str) -> bool:
        """将后续操作切换到指定窗口或标签页。

        Args:
            页面句柄: 目标窗口或标签页的句柄，可从 `取所有页面句柄()` 取得。

        Raises:
            NoSuchWindowException: 指定窗口不存在或已关闭。
        """
        self.浏览器.switch_to.window(页面句柄)
        return True

    def 提示框同意(self) -> bool:
        """确认当前提示框。"""
        self.浏览器.switch_to.alert.accept()
        return True

    def 提示框取消(self) -> bool:
        """取消当前提示框。"""
        self.浏览器.switch_to.alert.dismiss()
        return True

    def 提示框发送文本(self, 内容: str) -> bool:
        """向可输入文字的提示框发送文本。

        Args:
            内容: 写入当前 prompt 输入框的文本。需要确认时再调用 `提示框同意()`。
        """
        self.浏览器.switch_to.alert.send_keys(内容)
        return True

    def 提示框取文本(self) -> str:
        """读取当前提示框显示的消息。"""
        return self.浏览器.switch_to.alert.text

    def 提示框置焦点(self) -> Alert:
        """返回当前提示框对象。"""
        return self.浏览器.switch_to.alert

    def 取元素从id(self, id: str | int) -> 浏览器元素操作 | Literal[False]:
        """返回首个匹配元素，没有匹配时返回 False。

        Args:
            id: 待匹配的 id 属性值，整数会先转换成字符串。
        """
        结果 = self.浏览器.find_elements(By.ID, str(id))
        if len(结果) == 0:
            return False
        return 浏览器元素操作(self.浏览器, 结果[0])

    def 取元素从name(self, name: str) -> list[浏览器元素操作]:
        """按 name 属性查找所有元素。

        Args:
            name: 待匹配的 name 属性值，例如表单字段名。

        Returns:
            按驱动返回顺序排列的元素列表。没有匹配项时返回空列表。
        """
        return _取元素列表(self.浏览器, By.NAME, name)

    def 取元素从xpath(self, xpath: str) -> list[浏览器元素操作]:
        """按 XPath 表达式查找所有元素。

        Args:
            xpath: 选取目标节点的 XPath 表达式，例如 `//main//h2`。

        Returns:
            按驱动返回顺序排列的元素列表。没有匹配项时返回空列表。
        """
        return _取元素列表(self.浏览器, By.XPATH, xpath)

    def 取元素从link_text(self, text: str) -> list[浏览器元素操作]:
        """按完整的可见文字查找链接。

        Args:
            text: 链接的完整可见文字，不填写目标网址。

        Returns:
            按驱动返回顺序排列的元素列表。没有匹配项时返回空列表。
        """
        return _取元素列表(self.浏览器, By.LINK_TEXT, text)

    def 取元素从partial_link_text(self, text: str) -> list[浏览器元素操作]:
        """按部分可见文字查找链接。

        Args:
            text: 链接可见文字中需要包含的片段。

        Returns:
            按驱动返回顺序排列的元素列表。没有匹配项时返回空列表。
        """
        return _取元素列表(self.浏览器, By.PARTIAL_LINK_TEXT, text)

    def 取元素从tag_name(self, tagname: str) -> list[浏览器元素操作]:
        """查找指定 HTML 标签的所有元素。

        Args:
            tagname: HTML 标签名，例如 `button`，不带尖括号。

        Returns:
            按驱动返回顺序排列的元素列表。没有匹配项时返回空列表。
        """
        return _取元素列表(self.浏览器, By.TAG_NAME, tagname)

    def 取元素从class_name(self, name: str) -> list[浏览器元素操作]:
        """查找具有指定类名的所有元素。

        Args:
            name: 元素的单个类名，例如 `result`，不带前导点。

        Returns:
            按驱动返回顺序排列的元素列表。没有匹配项时返回空列表。
        """
        return _取元素列表(self.浏览器, By.CLASS_NAME, name)

    def 取元素从css_selector(self, css: str) -> list[浏览器元素操作]:
        """按 CSS 选择器查找所有元素。

        Args:
            css: 匹配目标元素的 CSS 选择器，例如 `form input`。

        Returns:
            按驱动返回顺序排列的元素列表。没有匹配项时返回空列表。
        """
        return _取元素列表(self.浏览器, By.CSS_SELECTOR, css)

    def 最大化(self) -> bool:
        """最大化当前窗口。"""
        self.浏览器.maximize_window()
        return True

    def 最小化(self) -> bool:
        """最小化当前窗口。"""
        self.浏览器.minimize_window()
        return True

    def 取名称(self) -> str:
        """返回当前浏览器名称。"""
        return self.浏览器.name

    def 取窗口坐标(self) -> dict:
        """返回窗口左上角的 x、y 坐标，单位为像素。"""
        return self.浏览器.get_window_position()

    def 取窗口矩形(self) -> dict:
        """返回窗口的 x、y 坐标及宽高，单位为像素。"""
        return self.浏览器.get_window_rect()

    def 取窗口宽度高度(self) -> dict:
        """返回窗口宽度和高度，单位为像素。"""
        return self.浏览器.get_window_size()

    def 取所有Cookie(self) -> list[dict]:
        """列出当前页面可访问的 Cookie。"""
        return self.浏览器.get_cookies()

    def 取指定Cookie(self, name: str) -> dict | None:
        """按名称读取 Cookie。找到时返回字典，找不到时返回 None。

        Args:
            name: 当前页面可访问的 Cookie 名称，区分大小写。
        """
        return self.浏览器.get_cookie(name)

    def 添加Cookie(self, cookie_dict: dict) -> bool:
        """向当前浏览器会话写入 Cookie。请先打开对应域名的页面。

        Args:
            cookie_dict: 至少包含 `name` 和 `value` 的字典。若指定 `domain`，须与当前页面的域匹配。
        """
        self.浏览器.add_cookie(cookie_dict)
        return True

    def 删除指定Cookie(self, name: str) -> bool:
        """按名称删除当前页面可访问的 Cookie。

        Args:
            name: 当前页面可访问的 Cookie 名称，区分大小写。
        """
        self.浏览器.delete_cookie(name)
        return True

    def 删除所有Cookie(self) -> bool:
        """删除当前页面可访问的全部 Cookie。"""
        self.浏览器.delete_all_cookies()
        return True

    def 运行JS(self, *args: Any) -> Any:
        """在当前文档中同步执行 JavaScript。

        Args:
            args: 第一项是可信脚本文本，后续值依次对应脚本里的 `arguments[0]`、`arguments[1]` 等。

        Returns:
            脚本用 `return` 返回的值。没有返回值时为 None。
        """
        return self.浏览器.execute_script(*args)

    def 运行JS异步(self, *args: Any) -> Any:
        """在当前文档中运行异步脚本，等待脚本调用完成回调。

        Args:
            args: 第一项是可信脚本文本，后续值作为脚本参数。Selenium 会在参数末尾附加完成回调。

        Returns:
            脚本调用完成回调时传给它的结果。

        Raises:
            TimeoutException: 脚本未在设定的时间内完成回调。
        """
        return self.浏览器.execute_async_script(*args)

    def 新建页面(self, URL: str) -> bool:
        """请求打开新页面。需要操作新页面时，请另行调用 `切换页面`。

        Args:
            URL: 要在新窗口或标签页打开的网址。

        Returns:
            脚本执行成功返回 True。弹窗被浏览器拦截时也可能返回 True。
        """
        self.浏览器.execute_script("window.open(arguments[0])", URL)
        return True

    def 置滚动条位置(self, 横向: int = 0, 纵向: int = 0) -> bool:
        """把页面滚动到指定位置，两个坐标都省略时回到左上角。

        Args:
            横向: 相对文档左侧的水平位置，单位为像素。
            纵向: 相对文档顶部的垂直位置，单位为像素。
        """
        self.浏览器.execute_script("window.scrollTo(arguments[0],arguments[1]);", 横向, 纵向)
        return True

    def 滚动条靠左(self) -> bool:
        """将水平滚动位置设为 0，保留垂直位置。"""
        return _滚动到边缘(self.浏览器, "scrollLeft", 0)

    def 滚动条靠右(self) -> bool:
        """将水平滚动位置设为 10000 像素。超宽页面可能仍未到达右侧。"""
        return _滚动到边缘(self.浏览器, "scrollLeft", 10000)

    def 滚动条靠顶(self) -> bool:
        """将垂直滚动位置设为 0，保留水平位置。"""
        return _滚动到边缘(self.浏览器, "scrollTop", 0)

    def 滚动条靠底(self) -> bool:
        """将垂直滚动位置设为 10000 像素。超长页面可能仍未到达底部。"""
        return _滚动到边缘(self.浏览器, "scrollTop", 10000)

    def 窗口截图保存(self, 保存地址: str) -> bool:
        """将当前可见页面保存为 PNG 文件。

        Args:
            保存地址: PNG 文件路径。父目录须已存在，同名文件会被覆盖。

        Returns:
            保存成功返回 True，写入文件失败返回 False。
        """
        return self.浏览器.save_screenshot(保存地址)

    def 截图保存(self, 保存地址: str) -> bool:
        """将当前可见页面保存为 PNG 文件。

        Args:
            保存地址: PNG 文件路径。父目录须已存在，同名文件会被覆盖。

        Returns:
            保存成功返回 True，写入文件失败返回 False。
        """
        return self.浏览器.get_screenshot_as_file(保存地址)

    def 截图base64(self) -> str:
        """将当前可见页面的截图编码为 Base64 字符串。"""
        return self.浏览器.get_screenshot_as_base64()

    def 截图png(self) -> bytes:
        """以二进制数据获取当前窗口的屏幕快照。"""
        return self.浏览器.get_screenshot_as_png()

    def 置页面超时时间(self, 秒数: float) -> bool:
        """设置页面加载的超时时间。

        Args:
            秒数: 每次页面导航最多等待的秒数，超时会触发 TimeoutException。
        """
        self.浏览器.set_page_load_timeout(秒数)
        return True

    def 置JS超时时间(self, 秒数: float) -> bool:
        """设置脚本执行的超时时间。

        Args:
            秒数: 等待异步脚本调用完成回调的最长秒数。
        """
        self.浏览器.set_script_timeout(秒数)
        return True

    def 置浏览器位置(
        self,
        左边: int | None = None,
        顶边: int | None = None,
        宽度: int | None = None,
        高度: int | None = None,
    ) -> bool:
        """设置窗口的位置或尺寸。建议成对指定坐标或宽高。

        Args:
            左边: 窗口左上角的水平坐标，单位为像素，建议与顶边一起传入。
            顶边: 窗口左上角的垂直坐标，单位为像素，建议与左边一起传入。
            宽度: 窗口宽度，单位为像素，建议与高度一起传入。
            高度: 窗口高度，单位为像素，建议与宽度一起传入。

        Raises:
            InvalidArgumentException: 未传入任何位置或尺寸。
        """
        self.浏览器.set_window_rect(左边, 顶边, 宽度, 高度)
        return True

    def 鼠标抬起(self) -> bool:
        """释放按住的鼠标键。"""
        ActionChains(self.浏览器).release().perform()
        return True


class 浏览器元素操作:
    """封装 Selenium 元素查找结果及其所在的浏览器。"""

    def __init__(self, 浏览器: WebDriver, 元素: WebElement) -> None:
        """将已定位的页面元素与其浏览器会话一起封装。

        Args:
            浏览器: 定位元素时使用的原生 WebDriver 会话。
            元素: 该会话中已经定位到的原生 WebElement。
        """
        self.元素 = 元素
        self.浏览器 = 浏览器

    def 清空(self) -> bool:
        """清空输入框。"""
        self.元素.clear()
        return True

    def 输入(self, *args: str) -> bool:
        """向当前元素发送文本、文件路径或键盘常量。

        Args:
            args: 要依次发送的文本或键盘常量。上传文件时请向文件输入框传入文件的绝对路径。
        """
        self.元素.send_keys(*args)
        return True

    def 键盘指定输入(self, 键值: str) -> bool:
        """将指定按键发送到当前元素。

        Args:
            键值: 要发送的文本或按键常量，例如 `键盘_回车`。
        """
        ActionChains(self.浏览器).send_keys_to_element(self.元素, 键值).perform()
        return True

    def 点击(self) -> bool:
        """单击当前元素。"""
        self.元素.click()
        return True

    def 提交表单(self) -> bool:
        """提交元素所属的表单。"""
        self.元素.submit()
        return True

    def 取属性值(self, 属性名称: str) -> str | None:
        """读取元素属性，找不到对应值时返回 None。

        Args:
            属性名称: 元素的属性名，例如 `href`、`src` 或 `value`。
        """
        return self.元素.get_attribute(属性名称)

    def 取CSS属性值(self, 属性名称: str) -> str:
        """读取元素计算后的 CSS 属性值。

        Args:
            属性名称: 要读取的 CSS 属性名，例如 `font-size`。
        """
        return self.元素.value_of_css_property(属性名称)

    def 取坐标(self) -> dict:
        """返回元素的 x 和 y 坐标。"""
        return self.元素.location

    def 取宽度高度(self) -> dict:
        """返回元素的宽高。"""
        return self.元素.size

    def 是否显示可见(self) -> bool:
        """判断当前元素是否可见。"""
        return self.元素.is_displayed()

    def 是否选中(self) -> bool:
        """判断复选框、单选按钮或选项是否已选中。"""
        return self.元素.is_selected()

    def 是否启用(self) -> bool:
        """返回元素是否可操作。"""
        return self.元素.is_enabled()

    def 取文本(self) -> str:
        """读取当前元素的可见文本。"""
        return self.元素.text

    def 取源码(self) -> str | None:
        """返回元素的内部 HTML。"""
        return self.元素.get_attribute("innerHTML")

    def 取标签名称(self) -> str:
        """取得元素的 HTML 标签名。"""
        return self.元素.tag_name

    def 鼠标悬停(self) -> bool:
        """将鼠标移到元素上并悬停。"""
        ActionChains(self.浏览器).move_to_element(self.元素).perform()
        return True

    def 鼠标右键按下(self) -> bool:
        """在当前元素触发右键菜单。"""
        ActionChains(self.浏览器).context_click(self.元素).perform()
        return True

    def 鼠标双击(self) -> bool:
        """双击当前元素。"""
        ActionChains(self.浏览器).double_click(self.元素).perform()
        return True

    def 鼠标左键按住(self) -> bool:
        """在元素上按住鼠标左键，保持按下状态。"""
        ActionChains(self.浏览器).click_and_hold(self.元素).perform()
        return True

    def 鼠标拖动(self, 目标标识: WebElement) -> bool:
        """将当前元素拖到另一个元素上并释放。

        Args:
            目标标识: 要释放鼠标的原生 WebElement。已有封装对象时传入它的 `元素` 属性。
        """
        ActionChains(self.浏览器).drag_and_drop(self.元素, 目标标识).perform()
        return True

    def 鼠标拖动距离(self, X偏移量: int, Y偏移量: int) -> bool:
        """按相对距离拖动当前元素并释放。

        Args:
            X偏移量: 向右移动的像素数，负数表示向左。
            Y偏移量: 向下移动的像素数，负数表示向上。
        """
        ActionChains(self.浏览器).drag_and_drop_by_offset(self.元素, X偏移量, Y偏移量).perform()
        return True

    def 鼠标原地偏移(self, X偏移量: int, Y偏移量: int) -> bool:
        """从鼠标当前位置按指定偏移量移动。

        Args:
            X偏移量: 向右移动的像素数，负数表示向左。
            Y偏移量: 向下移动的像素数，负数表示向上。
        """
        ActionChains(self.浏览器).move_by_offset(X偏移量, Y偏移量).perform()
        return True

    def 鼠标移到元素中间(self) -> bool:
        """将鼠标移到当前元素中心。"""
        ActionChains(self.浏览器).move_to_element(self.元素).perform()
        return True

    def 鼠标移动(self, X偏移量: int, Y偏移量: int) -> bool:
        """将鼠标移到相对当前元素可见中心点的指定位置。

        Args:
            X偏移量: 向右移动的像素数，负数表示向左。
            Y偏移量: 向下移动的像素数，负数表示向上。
        """
        ActionChains(self.浏览器).move_to_element_with_offset(self.元素, X偏移量, Y偏移量).perform()
        return True

    def 鼠标抬起(self) -> bool:
        """在当前元素上释放鼠标键。"""
        ActionChains(self.浏览器).release(self.元素).perform()
        return True

    def 按下全选(self) -> bool:
        """发送 Ctrl+A。"""
        self.元素.send_keys(键盘_CTRL, "a")
        return True

    def 按下复制(self) -> bool:
        """发送 Ctrl+C。"""
        self.元素.send_keys(键盘_CTRL, "c")
        return True

    def 按下剪切(self) -> bool:
        """发送 Ctrl+X。"""
        self.元素.send_keys(键盘_CTRL, "x")
        return True

    def 按下粘贴(self) -> bool:
        """发送 Ctrl+V。"""
        self.元素.send_keys(键盘_CTRL, "v")
        return True

    def 下拉框选择值(self, value: str) -> bool:
        """按 value 属性选择下拉框中的选项。

        Args:
            value: 目标 option 的 value 属性值。
        """
        Select(self.元素).select_by_value(value)
        return True

    def 下拉框选择索引(self, id: str | int) -> bool:
        """按序号选择下拉框中的选项。

        Args:
            id: 选项序号，从 0 开始，可传整数或其字符串形式。
        """
        Select(self.元素).select_by_index(id)
        return True

    def 下拉框选择文本(self, text: str) -> bool:
        """按可见文字选择下拉框中的选项。

        Args:
            text: 目标选项显示给用户的完整文字。
        """
        Select(self.元素).select_by_visible_text(text)
        return True

    def 下拉框全部取消选中(self) -> bool:
        """清空多选下拉框的选择。"""
        Select(self.元素).deselect_all()
        return True

    def 下拉框取消选中索引(self, id: str | int) -> bool:
        """按序号取消多选下拉框中的选项。

        Args:
            id: 选项序号，从 0 开始，可传整数或其字符串形式。
        """
        Select(self.元素).deselect_by_index(id)
        return True

    def 下拉框取消选中值(self, value: str) -> bool:
        """按 value 属性取消多选下拉框中的选项。

        Args:
            value: 要取消选中的 option 的 value 属性值。
        """
        Select(self.元素).deselect_by_value(value)
        return True

    def 下拉框取消选中文本(self, text: str) -> bool:
        """按可见文字取消多选下拉框中的选项。

        Args:
            text: 要取消选中的选项的完整可见文字。
        """
        Select(self.元素).deselect_by_visible_text(text)
        return True

    def 下拉框取全部选中项(self) -> list[WebElement]:
        """以原生 WebElement 列表返回下拉框中的全部已选项。"""
        return Select(self.元素).all_selected_options

    def 下拉框取选中项(self) -> WebElement:
        """读取下拉框中第一个选中的选项。

        Raises:
            NoSuchElementException: 下拉框中没有已选项。
        """
        return Select(self.元素).first_selected_option

    def 下拉框取列表项(self) -> list[WebElement]:
        """按页面顺序列出下拉框中的所有选项。"""
        return Select(self.元素).options

    def 取矩形(self) -> dict:
        """读取元素位置和大小。"""
        return self.元素.rect

    def 截图保存(self, 文件名: str) -> bool:
        """将当前元素的截图保存为 PNG 文件。

        Args:
            文件名: PNG 文件路径。父目录须已存在，同名文件会被覆盖。

        Returns:
            保存成功返回 True，写入文件失败返回 False。
        """
        return self.元素.screenshot(文件名)

    def 截图base64(self) -> str:
        """将当前元素的截图编码为 Base64 字符串。"""
        return self.元素.screenshot_as_base64

    def 截图png(self) -> bytes:
        """返回当前元素的 PNG 图像字节。"""
        return self.元素.screenshot_as_png
