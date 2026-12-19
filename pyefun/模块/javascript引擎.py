"""使用 PyExecJS 执行可信 JavaScript，默认需要 Node.js。

安装 `pyefun[automation]` 后还需要系统提供对应的 JavaScript 运行时。
"""

from __future__ import annotations

from typing import Any


class javscript:
    """加载脚本后可按名称调用 JavaScript 函数，类名保留旧拼法。"""

    def __init__(self, 运行环境名称: str = "Node") -> None:
        """为当前实例选择本机可用的 JavaScript 运行时。

        Args:
            运行环境名称: PyExecJS 能找到的运行时名称，例如 `Node`。
        """
        self.设置运行环境(运行环境名称)

    def 取运行环境(self) -> str:
        """返回当前 JavaScript 运行时名称。"""
        return self._runtime.name

    def 设置运行环境(self, 运行环境名称: str = "Node") -> None:
        """切换运行时，丢弃先前加载的脚本。

        Args:
            运行环境名称: PyExecJS 能找到的运行时名称，例如 `Node`。
        """
        import execjs

        self._runtime = self.jscript = execjs.get(运行环境名称)

    def 加载代码(self, js代码: str) -> None:
        """编译可信的脚本代码，替换当前上下文。

        Args:
            js代码: 含函数定义或初始化语句的可信 JavaScript 源码。
        """
        self.jscript = self._runtime.compile(js代码)

    def 执行(self, 函数名: str, *参数: Any) -> Any:
        """调用已加载的函数并返回转换为 Python 类型的结果。

        Args:
            函数名: 脚本中已定义的 JavaScript 函数名。
            参数: 按声明顺序传入，可用 JSON 表示的参数值。
        """
        return self.jscript.call(函数名, *参数)

    def 运行(self, js代码: str) -> Any:
        """在当前上下文中计算表达式。

        Args:
            js代码: 要计算的可信 JavaScript 表达式，可引用已加载的函数。

        Returns:
            表达式的值，转换为 Python 对象。
        """
        return self.jscript.eval(js代码)


def 运行js(加载js的代码: str, 运行js代码: str, 运行环境名称: str = "Node") -> Any:
    """编译可信脚本并计算表达式，传播编译或执行错误。

    Args:
        加载js的代码: 定义函数或变量的可信 JavaScript 源码。
        运行js代码: 在上述脚本环境中计算的表达式。
        运行环境名称: PyExecJS 能找到的运行时名称，例如 `Node`。

    Returns:
        表达式的结果，转换为 Python 对象。
    """
    import execjs

    ctx = execjs.get(运行环境名称).compile(加载js的代码)
    return ctx.eval(运行js代码)
