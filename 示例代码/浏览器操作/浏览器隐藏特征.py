"""保留历史文件名。使用本机测试页展示浏览器特征，读取页面源码。"""


def main() -> None:
    if __package__:
        from ._本地页面 import 浏览本地页面
    else:
        from _本地页面 import 浏览本地页面

    页面 = '<p id="语言"></p><script>document.querySelector("p").textContent = navigator.language</script>'
    with 浏览本地页面(页面) as 浏览器:
        元素 = 浏览器.取元素从id("语言")
        语言 = 元素.取文本() if 元素 else ""
        if not 语言:
            raise RuntimeError("本地页未能读取浏览器语言")
        print("浏览器语言", 语言)
        print("本地页源码字符数", len(浏览器.取页面源码()))


if __name__ == "__main__":
    main()
