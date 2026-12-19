"""函数计算入口示例，使用运行环境已安装的 Chrome 和驱动读取内嵌页面标题。"""

import os


def handler(event: object, context: object) -> str:
    """显式调用时启动无头浏览器。结束或出错时释放驱动。"""
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service

    选项 = webdriver.ChromeOptions()
    选项.add_argument("--headless")
    选项.add_argument("--window-size=1366,768")
    选项.binary_location = os.environ["CHROME_BINARY"]
    服务 = Service(executable_path=os.environ["CHROMEDRIVER"])
    with webdriver.Chrome(service=服务, options=选项) as 浏览器:
        浏览器.get("data:text/html,<title>PyEfun</title>")
        return 浏览器.title
