"""URL 路径的百分号转义。"""

from urllib.parse import quote, unquote


def url编码(欲编码的文本: str, encoding: str = "utf-8") -> str:
    """按指定字符集转义文本，保留斜杠，空格转为 %20。"""
    return quote(欲编码的文本, encoding=encoding)


def url解码(url: str | bytes, encoding: str = "utf-8") -> str:
    """还原百分号转义文本，保留加号，无法解码的字节使用替代字符。"""
    return unquote(url, encoding=encoding)
