"""在内嵌搜索页上演示输入、点击、显式等待和退出。"""

from shutil import which
from urllib.parse import quote

from pyefun import 时间统计

页面 = """
<title>本地搜索</title>
<input id="kw" class="search">
<button id="su" onclick="document.querySelector('.result').textContent =
    document.getElementById('kw').value">搜索</button>
<div class="result"></div>
"""


def main() -> None:
    from selenium.webdriver import ChromeOptions

    from pyefun.seleniumUtil.seleniumUtil import 浏览器类

    驱动 = which("chromedriver")
    if not 驱动:
        raise RuntimeError("需要在 PATH 中提供与 Chrome 匹配的 chromedriver")
    选项 = ChromeOptions()
    选项.add_argument("--headless")
    浏览器 = 浏览器类()
    浏览器.获取本地chrome(驱动, 选项)
    try:
        浏览器.浏览网页("data:text/html;charset=utf-8," + quote(页面), 隐藏Navigator=False)
        print(浏览器.取页面标题(), 浏览器.取名称())
        with 时间统计("页面就绪"):
            if not 浏览器.等待元素显示(5, "search"):
                raise TimeoutError("搜索框未显示")
        输入框 = 浏览器.取元素从id("kw")
        按钮 = 浏览器.取元素从id("su")
        if not 输入框 or not 按钮:
            raise RuntimeError("没有找到页面控件")
        输入框.输入("pyefun")
        按钮.点击()
        with 时间统计("结果就绪"):
            if not 浏览器.等待元素显示(5, "result"):
                raise TimeoutError("搜索结果未显示")
        for 元素 in 浏览器.取元素从class_name("result"):
            print(元素.取文本())
    finally:
        浏览器.退出()


if __name__ == "__main__":
    main()
