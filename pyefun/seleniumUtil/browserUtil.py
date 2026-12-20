"""使用 Selenium 启动本地或远程浏览器。可单独安装 Selenium，或通过 `pyefun[automation]` 安装。

以下函数直接返回的 WebDriver 由调用方管理，请在用完后调用 `quit()`。
"""

import hashlib
import logging
import os
from collections.abc import Iterable
from pathlib import Path

import requests
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.remote.webdriver import WebDriver

logger = logging.getLogger(__name__)
chromeDriverPath = ""
chromeBinaryLocation = ""


def 取md5(内容: str) -> str:
    """返回 UTF-8 文本的 MD5 十六进制标识，仅用于非安全用途。

    Args:
        内容: 要计算标识的原始文本，编码前保留所有空格和换行。
    """
    return hashlib.md5(内容.encode("utf8"), usedforsecurity=False).hexdigest()


def 浏览器_获取远程chrome(server_url: str = "http://127.0.0.1:4444/wd/hub") -> WebDriver:
    """在指定的远程 Selenium 节点创建 Chrome 会话。

    Args:
        server_url: 远程 WebDriver 服务的完整地址，默认连接本机 4444 端口的 `/wd/hub`。

    Returns:
        连接到新建 Chrome 会话的驱动，关闭时请调用 `quit()`。
    """
    return webdriver.Remote(command_executor=server_url, options=webdriver.ChromeOptions())


def 浏览器_获取本地chrome() -> WebDriver:
    """使用 Selenium 自带的驱动管理器启动 Chrome。"""
    return webdriver.Chrome()


def 浏览器_获取本地Firefox() -> WebDriver:
    """启动本地无头 Firefox。"""
    opt = webdriver.FirefoxOptions()
    opt.add_argument("--headless")
    return webdriver.Firefox(options=opt)


def 浏览器_是否就绪(远程浏览器地址: str = "http://127.0.0.1:4444/wd/hub") -> bool:
    """检查 Selenium 节点的状态，连接或响应异常时返回 False。

    Args:
        远程浏览器地址: Selenium 服务的根地址。调用时会追加 `/status`，请求超时设为 5 秒。
    """
    try:
        response = requests.get(远程浏览器地址.rstrip("/") + "/status", timeout=5)
        response.raise_for_status()
        return response.json()["value"]["ready"] is True
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return False


def 浏览器窗口最大化(driver: WebDriver) -> None:
    """最大化窗口，驱动无法最大化时改设为 1920 × 1080。

    Args:
        driver: 已创建的 Selenium 会话，操作其当前窗口。
    """
    try:
        driver.maximize_window()
    except WebDriverException:
        driver.set_window_size(1920, 1080)


def get_path_exists(path: Iterable[str]) -> str:
    """返回第一个存在的路径，没有匹配时返回空字符串。

    Args:
        path: 按优先级排列的候选路径序列。单个路径也要放在列表中。

    Examples:
        # 本例使用 Selenium，可通过 pyefun[automation] 安装。
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from pyefun.seleniumUtil.browserUtil import get_path_exists

        with TemporaryDirectory() as 目录:
            首选 = str(Path(目录) / "自定义配置")
            assert get_path_exists([首选, 目录]) == 目录
    """
    return next((v for v in path if os.path.exists(v)), "")


def 浏览器_函数计算环境初始化() -> str | bool:
    """在当前目录和 `/opt` 下查找已部署的驱动和浏览器，记录路径供自动启动时使用。

    Returns:
        Windows 上返回 False。其他系统返回已加载或初始化完成的提示。

    Raises:
        FileNotFoundError: 找不到 `chromedriver` 或 `headless-chromium`。
        PermissionError: 找到的程序没有执行权限。
    """
    global chromeDriverPath, chromeBinaryLocation
    if os.name == "nt":
        return False
    if chromeDriverPath and chromeBinaryLocation:
        return "浏览器环境已加载"
    folders = [Path(base, sub) for sub in ("", "chrome86", "chrome69") for base in (".", "/opt")]
    paths = []
    for name in ("chromedriver", "headless-chromium"):
        path = get_path_exists(str(d / name) for d in folders)
        if not path:
            raise FileNotFoundError(name)
        if not os.access(path, os.X_OK):
            raise PermissionError(path)
        paths.append(str(Path(path).resolve()))
    chromeDriverPath, chromeBinaryLocation = paths
    return "浏览器环境初始化完成"


def 输出(str: str) -> None:
    """在 Windows 上打印消息，其他系统写入模块日志。

    Args:
        str: 要写入控制台或日志的普通消息，请勿包含敏感信息。
    """
    if os.name == "nt":
        print(str)
    else:
        logger.info(str)


def 浏览器_自动获取chrome() -> WebDriver:
    """Windows 使用本地浏览器，其他系统以无头模式使用预设或默认驱动。"""
    if os.name == "nt":
        return 浏览器_获取本地chrome()
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")
    options.add_argument("--window-size=1366,768")
    if chromeBinaryLocation:
        options.binary_location = chromeBinaryLocation
    return webdriver.Chrome(service=Service(chromeDriverPath or None), options=options)
