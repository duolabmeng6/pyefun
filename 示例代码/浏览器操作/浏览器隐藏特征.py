"""保留历史文件名。使用本机测试页展示浏览器特征，读取页面源码。"""

from shutil import which
from urllib.parse import quote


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
        页面 = "<body><script>document.body.textContent = navigator.language</script></body>"
        浏览器.浏览网页("data:text/html;charset=utf-8," + quote(页面), 隐藏Navigator=False)
        print("本地页源码字符数", len(浏览器.取页面源码()))
    finally:
        浏览器.退出()


if __name__ == "__main__":
    main()
