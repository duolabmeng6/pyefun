"""通过 pyperclip 访问系统剪贴板，需要可用的桌面剪贴板后端。

依赖 `pyefun[automation]`。没有可用的系统后端时，读写可能抛出 PyperclipException。
"""


def 取剪辑板文本() -> str:
    """返回剪贴板文本，不含文本时返回空字符串。"""
    import pyperclip

    return pyperclip.paste()


def 置剪辑板文本(str: str) -> None:
    """以传入的文本替换当前剪贴板内容。

    Args:
        str: 要复制的文本，空字符串会清空剪贴板文本。
    """
    import pyperclip

    pyperclip.copy(str)


def 剪辑板中可有文本() -> bool:
    """检查剪贴板文本是否非空。"""
    return bool(取剪辑板文本())


def 清除剪辑板() -> None:
    """将剪贴板内容替换为空字符串。"""
    置剪辑板文本("")
