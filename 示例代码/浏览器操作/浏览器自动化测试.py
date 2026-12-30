"""在本地搜索页上演示输入、点击、显式等待和退出。"""

from pyefun import 时间统计

页面 = """
<title>本地搜索</title>
<input id="kw" class="search">
<button id="su" onclick="document.querySelector('.result').textContent =
    document.getElementById('kw').value">搜索</button>
<div class="result"></div>
"""


def main() -> None:
    if __package__:
        from ._本地页面 import 浏览本地页面
    else:
        from _本地页面 import 浏览本地页面

    with 浏览本地页面(页面) as 浏览器:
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


if __name__ == "__main__":
    main()
