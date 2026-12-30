"""URL 路径的百分号转义。"""

from collections.abc import Callable as _Callable
from urllib.parse import quote, unquote

from ..核心支持库.编码转换 import 编码_URL编码 as _编码
from ..核心支持库.编码转换 import 编码_URL解码 as _解码

# 使用 functools.wraps 保留的原函数。这里要抛出异常，不能沿用基础入口的 False 返回值。
_URL编码: _Callable[[str], str] = _编码.__wrapped__
_URL解码: _Callable[[str | bytes], str] = _解码.__wrapped__


def url编码(欲编码的文本: str, encoding: str = "utf-8") -> str:
    """按指定字符集转义文本，保留斜杠，空格转为 %20。

    Args:
        欲编码的文本: 待转义的 URL 路径文本，路径中的斜杠会保留。
        encoding: 百分号转义前将字符转换为字节所用的编码。

    Examples:
        from pyefun.编码解码 import url编码, url解码

        路径 = url编码("资料/a b+c")
        assert 路径.endswith("/a%20b%2Bc")
        assert url解码(路径) == "资料/a b+c"
    """
    if type(encoding) is str and encoding == "utf-8" and type(欲编码的文本) is str:
        return _URL编码(欲编码的文本)
    return quote(欲编码的文本, encoding=encoding)


def url解码(url: str | bytes, encoding: str = "utf-8") -> str:
    """还原百分号转义文本，保留加号，无法解码的字节使用替代字符。

    Args:
        url: 含百分号转义的文本或字节串。`+` 会作为普通字符保留。
        encoding: 解释百分号转义字节所用的字符集，通常与编码时一致。
    """
    if type(encoding) is str and encoding == "utf-8" and type(url) in (str, bytes):
        return _URL解码(url)
    return unquote(url, encoding=encoding)
