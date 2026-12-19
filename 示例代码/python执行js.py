"""用 PyExecJS 执行内置的加法示例。默认使用本地 Node.js。"""

from pyefun.模块.javascript引擎 import javscript, 运行js


def main(运行环境: str = "Node") -> None:
    """Windows 安装了相应引擎时，也可传入 JScript。"""
    引擎 = javscript(运行环境)
    print(引擎.运行("1 + 2"), 引擎.取运行环境())
    脚本 = "function add(x, y) { return x + y; }"
    引擎.加载代码(脚本)
    print(引擎.执行("add", 1, 2))
    print(引擎.运行("add(1,2)"))
    print(运行js(脚本, "add(1,2)", 运行环境))


if __name__ == "__main__":
    main()
