"""Selenium 4 浏览器、元素操作和 WebDriver 键盘常量。"""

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


def 下载文件(url: str, save_file_path: str | Path | None = None) -> str | Path | None:
    """下载到指定路径，网络失败时返回 None。省略路径则使用 URL 的文件名。"""
    if not save_file_path:
        save_file_path = Path(urlsplit(url).path).name
        if not save_file_path:
            raise ValueError("请指定下载文件名")
    try:
        with requests.get(url, stream=True, timeout=30) as response:
            response.raise_for_status()
            with open(save_file_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
        return save_file_path
    except requests.RequestException:
        return None


def 浏览器初始化本地环境() -> str | None:
    """返回 PATH 中的 chromedriver，未找到时返回 None，启动时交由 Selenium Manager 处理。"""
    return shutil.which("chromedriver")


class 浏览器类:
    """管理一个 WebDriver 会话。用完请调用退出。"""

    def 远程浏览器是否就绪(self, 远程浏览器地址: str = "http://127.0.0.1:4444/wd/hub") -> bool:
        """检查远程节点是否已就绪。"""
        return 浏览器_是否就绪(远程浏览器地址)

    def 获取远程chrome(self, server_url: str = "http://127.0.0.1:4444/wd/hub") -> WebDriver:
        """用无头模式启动远程 Chrome。"""
        options = webdriver.ChromeOptions()
        options.add_argument("--headless")
        self.浏览器 = webdriver.Remote(command_executor=server_url, options=options)
        return self.浏览器

    def 获取本地chrome(
        self, 驱动路径: str = "chromedriver", chrome_options: webdriver.ChromeOptions | None = None
    ) -> WebDriver:
        """按驱动路径和浏览器选项创建会话。"""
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
        """按指定选项创建 Chrome 会话，代理可写为主机名和端口。"""
        chrome_options = webdriver.ChromeOptions()
        if 无痕模式:
            chrome_options.add_argument("--incognito")
        if 无头模式:
            chrome_options.add_argument("--headless")
        if 隐藏自动化提示:
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        if 隐藏滚动条:
            chrome_options.add_argument("--hide-scrollbars")
        if 禁止加载图片:
            chrome_options.add_argument("blink-settings=imagesEnabled=false")
        if 禁用插件:
            chrome_options.add_argument("--disable-plugins")
        if 禁止Javascript:
            chrome_options.add_argument("--disable-javascript")
        if 禁止密码保存提示:
            prefs = {}
            prefs["credentials_enable_service"] = False
            prefs["profile.password_manager_enabled"] = False
            chrome_options.add_experimental_option("prefs", prefs)
        if 禁止策略化:
            chrome_options.add_argument("--disable-infobars")
        if 禁用弹窗:
            chrome_options.add_argument("--disable-popup-blocking")
        if 禁用JAVA:
            chrome_options.add_argument("–disable-java")
        if not 沙盒运行:
            chrome_options.add_argument("--no-sandbox")
        if user_agent:
            chrome_options.add_argument("User-Agent=" + user_agent)
        if 编码:
            chrome_options.add_argument(编码)
        if 禁止使用GPU:
            chrome_options.add_argument("--disable-gpu")
        if 代理:
            chrome_options.add_argument("--proxy-server=http://" + 代理)
        if 谷歌浏览器路径:
            chrome_options.binary_location = 谷歌浏览器路径
        if 初始运行:
            chrome_options.add_argument("–first run")
        if 谷歌浏览器数据目录:
            chrome_options.add_argument("--user-data-dir=" + 谷歌浏览器数据目录)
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
        """在当前窗口打开指定网址。"""
        self.浏览器.get(URL地址)
        if 隐藏Navigator:
            script = "Object.defineProperty(navigator,'webdriver',{get: ()=> false,});"
            self.浏览器.execute_script(script)
        return True

    def 等待元素加载(self, By元素类型: int = 0, 元素名称: str = "", 等待秒数: float = 60) -> bool:
        """成功返回真,失败返回假 ,By元素类型参数0是css_selector 谷歌直接复制 1 是id属性 2是name属性, 3 是链接名称 4是xpath属性 5是class_name属性 6是tag_name属性 7,模糊 链接名称"""
        if By元素类型 == 0:
            a = By.CSS_SELECTOR
        elif By元素类型 == 1:
            a = By.ID
        elif By元素类型 == 2:
            a = By.NAME
        elif By元素类型 == 3:
            a = By.LINK_TEXT
        elif By元素类型 == 4:
            a = By.XPATH
        elif By元素类型 == 5:
            a = By.CLASS_NAME
        elif By元素类型 == 6:
            a = By.TAG_NAME
        elif By元素类型 == 7:
            a = By.PARTIAL_LINK_TEXT
        else:
            raise ValueError("元素类型应在 0 到 7 之间")
        try:
            WebDriverWait(self.浏览器, 等待秒数).until(
                EC.presence_of_element_located((a, 元素名称))
            )
            return True
        except TimeoutException:
            return False

    def 等待元素显示(self, 等待时间: float = 5, className: str = "") -> bool:
        """按类名等待指定秒数，超时返回 False。"""
        try:
            WebDriverWait(self.浏览器, 等待时间, 0.5, ignored_exceptions=TimeoutException).until(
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
        """如果只有一个页面标签则会关闭浏览器"""
        self.浏览器.close()
        return True

    def 退出(self) -> bool:
        """关闭浏览器"""
        self.浏览器.quit()
        return True

    def 全屏(self) -> bool:
        """等于按了F11 浏览器窗口全屏显示"""
        self.浏览器.fullscreen_window()
        return True

    def 置浏览器宽度高度(self, 宽度: int | None, 高度: int | None) -> bool:
        """按像素设置窗口尺寸。"""
        self.浏览器.set_window_size(宽度, 高度)
        return True

    def 后退(self) -> bool:
        """控制浏览器后退"""
        self.浏览器.back()
        return True

    def 前进(self) -> bool:
        """控制浏览器前进"""
        self.浏览器.forward()
        return True

    def 刷新页面(self) -> bool:
        """重新加载当前页面。"""
        self.浏览器.refresh()
        return True

    def 进入Frame页面(self, Frame标识: str | int | WebElement) -> bool:
        """默认可以直接取表单的id 或name属性。如果iframe没有可用的id和name属性可以通过定位获取的标识直接传入"""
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
        """返回所有窗口的句柄到当前会话"""
        return self.浏览器.window_handles

    def 取当前页面句柄(self) -> str:
        """获得当前窗口句柄"""
        return self.浏览器.current_window_handle

    def 切换页面(self, 页面句柄: str) -> bool:
        """用于不同窗口的切换"""
        self.浏览器.switch_to.window(页面句柄)
        return True

    def 提示框同意(self) -> bool:
        """接受现有警告框"""
        self.浏览器.switch_to.alert.accept()
        return True

    def 提示框取消(self) -> bool:
        """解散现有警告框"""
        self.浏览器.switch_to.alert.dismiss()
        return True

    def 提示框发送文本(self, 内容: str) -> bool:
        """发送文本至警告框。keysToSend：将文本发送至警告框"""
        self.浏览器.switch_to.alert.send_keys(内容)
        return True

    def 提示框取文本(self) -> str:
        """返回 alert/confirm/prompt 中的文字信息"""
        return self.浏览器.switch_to.alert.text

    def 提示框置焦点(self) -> Alert:
        """返回当前提示框对象。"""
        return self.浏览器.switch_to.alert

    def 取元素从id(self, id: str | int) -> 浏览器元素操作 | Literal[False]:
        """返回首个匹配元素，没有匹配时返回 False。"""
        结果 = self.浏览器.find_elements(By.ID, str(id))
        if len(结果) == 0:
            return False
        return 浏览器元素操作(self.浏览器, 结果[0])

    def 取元素从name(self, name: str) -> list[浏览器元素操作]:
        """通过元素name定位,匹配多个则返回对象列表"""
        return [浏览器元素操作(self.浏览器, x) for x in self.浏览器.find_elements(By.NAME, name)]

    def 取元素从xpath(self, xpath: str) -> list[浏览器元素操作]:
        """通过xpath表达式定位,匹配多个则返回对象列表"""
        return [浏览器元素操作(self.浏览器, x) for x in self.浏览器.find_elements(By.XPATH, xpath)]

    def 取元素从link_text(self, text: str) -> list[浏览器元素操作]:
        """通过完整超链接定位,匹配多个则返回对象列表"""
        return [
            浏览器元素操作(self.浏览器, x) for x in self.浏览器.find_elements(By.LINK_TEXT, text)
        ]

    def 取元素从partial_link_text(self, text: str) -> list[浏览器元素操作]:
        """通过部分链接定位,匹配多个则返回对象列表"""
        return [
            浏览器元素操作(self.浏览器, x)
            for x in self.浏览器.find_elements(By.PARTIAL_LINK_TEXT, text)
        ]

    def 取元素从tag_name(self, tagname: str) -> list[浏览器元素操作]:
        """通过标签定位,匹配多个则返回对象列表"""
        return [
            浏览器元素操作(self.浏览器, x) for x in self.浏览器.find_elements(By.TAG_NAME, tagname)
        ]

    def 取元素从class_name(self, name: str) -> list[浏览器元素操作]:
        """通过类名进行定位,匹配多个则返回对象列表"""
        return [
            浏览器元素操作(self.浏览器, x) for x in self.浏览器.find_elements(By.CLASS_NAME, name)
        ]

    def 取元素从css_selector(self, css: str) -> list[浏览器元素操作]:
        """通过css选择器进行定位,匹配多个则返回对象列表"""
        return [
            浏览器元素操作(self.浏览器, x) for x in self.浏览器.find_elements(By.CSS_SELECTOR, css)
        ]

    def 最大化(self) -> bool:
        """浏览器窗口最大化"""
        self.浏览器.maximize_window()
        return True

    def 最小化(self) -> bool:
        """浏览器窗口最小化"""
        self.浏览器.minimize_window()
        return True

    def 取名称(self) -> str:
        """查看浏览器的名字"""
        return self.浏览器.name

    def 取窗口坐标(self) -> dict:
        """获取当前窗口的坐标"""
        return self.浏览器.get_window_position()

    def 取窗口矩形(self) -> dict:
        """获取窗口的x，y坐标以及当前窗口的高度和宽度"""
        return self.浏览器.get_window_rect()

    def 取窗口宽度高度(self) -> dict:
        """获取当前窗口的尺寸"""
        return self.浏览器.get_window_size()

    def 取所有Cookie(self) -> list[dict]:
        """获得所有cookie信息"""
        return self.浏览器.get_cookies()

    def 取指定Cookie(self, name: str) -> dict | None:
        """返回字典的key为“name”的cookie信息"""
        return self.浏览器.get_cookie(name)

    def 添加Cookie(self, cookie_dict: dict) -> bool:
        """添加cookie。“cookie_dict”指字典对象，必须有name 和value 值"""
        self.浏览器.add_cookie(cookie_dict)
        return True

    def 删除指定Cookie(self, name: str) -> bool:
        """删除cookie信息。“name”是要删除的cookie的名称"""
        self.浏览器.delete_cookie(name)
        return True

    def 删除所有Cookie(self) -> bool:
        """删除所有cookie信息"""
        self.浏览器.delete_all_cookies()
        return True

    def 运行JS(self, *args: Any) -> Any:
        """执行 JavaScript，参数按位置传入。"""
        return self.浏览器.execute_script(*args)

    def 运行JS异步(self, *args: Any) -> Any:
        """执行js代码"""
        return self.浏览器.execute_async_script(*args)

    def 新建页面(self, URL: str) -> bool:
        """通过javascript打开新页面"""
        self.浏览器.execute_script("window.open(arguments[0])", URL)
        return True

    def 置滚动条位置(self, 横向: int = 0, 纵向: int = 0) -> bool:
        """通过javascript设置浏览器窗口的滚动条位置"""
        self.浏览器.execute_script("window.scrollTo(arguments[0],arguments[1]);", 横向, 纵向)
        return True

    def 滚动条靠左(self) -> bool:
        """通过javascript设置浏览器窗口的滚动条位置"""
        js = "var q=document.documentElement.scrollLeft=0"
        self.浏览器.execute_script(js)
        return True

    def 滚动条靠右(self) -> bool:
        """通过javascript设置浏览器窗口的滚动条位置"""
        js = "var q=document.documentElement.scrollLeft=10000"
        self.浏览器.execute_script(js)
        return True

    def 滚动条靠顶(self) -> bool:
        """通过javascript设置浏览器窗口的滚动条位置"""
        js = "var q=document.documentElement.scrollTop=0"
        self.浏览器.execute_script(js)
        return True

    def 滚动条靠底(self) -> bool:
        """通过javascript设置浏览器窗口的滚动条位置"""
        js = "var q=document.documentElement.scrollTop=10000"
        self.浏览器.execute_script(js)
        return True

    def 窗口截图保存(self, 保存地址: str) -> bool:
        """将当前窗口的屏幕快照保存到PNG图像文件中"""
        return self.浏览器.save_screenshot(保存地址)

    def 截图保存(self, 保存地址: str) -> bool:
        """用于截取当前窗口，并把图片保存到本地"""
        return self.浏览器.get_screenshot_as_file(保存地址)

    def 截图base64(self) -> str:
        """以base64编码的字符串获取当前窗口的屏幕快照"""
        return self.浏览器.get_screenshot_as_base64()

    def 截图png(self) -> bytes:
        """以二进制数据获取当前窗口的屏幕快照。"""
        return self.浏览器.get_screenshot_as_png()

    def 置页面超时时间(self, 秒数: float) -> bool:
        """设置等待页面加载完成的时间"""
        self.浏览器.set_page_load_timeout(秒数)
        return True

    def 置JS超时时间(self, 秒数: float) -> bool:
        """设置脚本在执行过程中应等待的时间"""
        self.浏览器.set_script_timeout(秒数)
        return True

    def 置浏览器位置(
        self,
        左边: int | None = None,
        顶边: int | None = None,
        宽度: int | None = None,
        高度: int | None = None,
    ) -> bool:
        """设置窗口的x，y坐标以及当前窗口的高度和宽度。"""
        self.浏览器.set_window_rect(左边, 顶边, 宽度, 高度)
        return True

    def 鼠标抬起(self) -> bool:
        """释放按住的鼠标键"""
        ActionChains(self.浏览器).release().perform()
        return True


class 浏览器元素操作:
    """封装 Selenium 元素查找结果及其所在的浏览器。"""

    def __init__(self, 浏览器: WebDriver, 元素: WebElement) -> None:
        self.元素 = 元素
        self.浏览器 = 浏览器

    def 清空(self) -> bool:
        """清空输入框。"""
        self.元素.clear()
        return True

    def 输入(self, *args: str) -> bool:
        """向当前元素发送文本、文件路径或键盘常量。"""
        self.元素.send_keys(*args)
        return True

    def 键盘指定输入(self, 键值: str) -> bool:
        """将键发送到元素,可以使用 键盘_*"""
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
        """获取元素属性值,如：value,str,img等属性"""
        return self.元素.get_attribute(属性名称)

    def 取CSS属性值(self, 属性名称: str) -> str:
        """获取CSS属性值"""
        return self.元素.value_of_css_property(属性名称)

    def 取坐标(self) -> dict:
        """返回元素的 x 和 y 坐标。"""
        return self.元素.location

    def 取宽度高度(self) -> dict:
        """返回元素的宽高。"""
        return self.元素.size

    def 是否显示可见(self) -> bool:
        """判断元素是否显示"""
        return self.元素.is_displayed()

    def 是否选中(self) -> bool:
        """判断元素是否选中状态"""
        return self.元素.is_selected()

    def 是否启用(self) -> bool:
        """返回元素是否可操作。"""
        return self.元素.is_enabled()

    def 取文本(self) -> str:
        """获取文本"""
        return self.元素.text

    def 取源码(self) -> str | None:
        """返回元素的内部 HTML。"""
        return self.元素.get_attribute("innerHTML")

    def 取标签名称(self) -> str:
        """返回元素的tagName"""
        return self.元素.tag_name

    def 鼠标悬停(self) -> bool:
        """执行鼠标悬停操作,一些网页鼠标悬停后才会加载下拉列表"""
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
        """按下鼠标左键在一个元素上"""
        ActionChains(self.浏览器).click_and_hold(self.元素).perform()
        return True

    def 鼠标拖动(self, 目标标识: WebElement) -> bool:
        """鼠标拖动(d.标识)"""
        ActionChains(self.浏览器).drag_and_drop(self.元素, 目标标识).perform()
        return True

    def 鼠标拖动距离(self, X偏移量: int, Y偏移量: int) -> bool:
        """然后移至目标偏移量并释放鼠标按钮"""
        ActionChains(self.浏览器).drag_and_drop_by_offset(self.元素, X偏移量, Y偏移量).perform()
        return True

    def 鼠标原地偏移(self, X偏移量: int, Y偏移量: int) -> bool:
        """将鼠标移动到当前鼠标位置的偏移处"""
        ActionChains(self.浏览器).move_by_offset(X偏移量, Y偏移量).perform()
        return True

    def 鼠标移到元素中间(self) -> bool:
        """将鼠标移到元素的中间"""
        ActionChains(self.浏览器).move_to_element(self.元素).perform()
        return True

    def 鼠标移动(self, X偏移量: int, Y偏移量: int) -> bool:
        """将鼠标移动指定元素的偏移量"""
        ActionChains(self.浏览器).move_to_element_with_offset(self.元素, X偏移量, Y偏移量).perform()
        return True

    def 鼠标抬起(self) -> bool:
        """释放元素上按住的鼠标键"""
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
        """select标签的value属性的值"""
        Select(self.元素).select_by_value(value)
        return True

    def 下拉框选择索引(self, id: str | int) -> bool:
        """下拉框的索引"""
        Select(self.元素).select_by_index(id)
        return True

    def 下拉框选择文本(self, text: str) -> bool:
        """下拉框的文本值"""
        Select(self.元素).select_by_visible_text(text)
        return True

    def 下拉框全部取消选中(self) -> bool:
        """清空多选下拉框的选择。"""
        Select(self.元素).deselect_all()
        return True

    def 下拉框取消选中索引(self, id: str | int) -> bool:
        """按从零开始的索引取消选择。"""
        Select(self.元素).deselect_by_index(id)
        return True

    def 下拉框取消选中值(self, value: str) -> bool:
        """按选项值取消选择。"""
        Select(self.元素).deselect_by_value(value)
        return True

    def 下拉框取消选中文本(self, text: str) -> bool:
        """按可见文本取消选择。"""
        Select(self.元素).deselect_by_visible_text(text)
        return True

    def 下拉框取全部选中项(self) -> list[WebElement]:
        """返回属于此选择标记的所有选择的选项的列表"""
        return Select(self.元素).all_selected_options

    def 下拉框取选中项(self) -> WebElement:
        """该选择标记中的第一个选择的选项（或正常选择中的当前选择的选项）"""
        return Select(self.元素).first_selected_option

    def 下拉框取列表项(self) -> list[WebElement]:
        """返回属于该选择标签的所有选项的列表"""
        return Select(self.元素).options

    def 取矩形(self) -> dict:
        """读取元素位置和大小。"""
        return self.元素.rect

    def 截图保存(self, 文件名: str) -> bool:
        """将当前元素的屏幕快照保存到PNG图像文件中"""
        return self.元素.screenshot(文件名)

    def 截图base64(self) -> str:
        """以base64编码字符串的形式获取当前元素的屏幕快照"""
        return self.元素.screenshot_as_base64

    def 截图png(self) -> bytes:
        """以二进制数据获取当前元素的屏幕截图"""
        return self.元素.screenshot_as_png
