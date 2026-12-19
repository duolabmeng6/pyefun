"""JSON 编解码，沿用 pyefun 默认的中文输出和转义规则。"""

from __future__ import annotations

import json
from typing import Any

__all__ = ["json到文本", "json加载"]

_HTML转义表 = str.maketrans({"<": r"\u003c", ">": r"\u003e", "&": r"\u0026"})


def json到文本(
    data: Any,
    html编码: bool = True,
    ascii编码: bool = False,
    斜杠转义: bool = True,
    缩进: int = 0,
) -> str:
    """编码为 JSON，默认保留中文并转义 <、>、& 和正斜杠。

    设置 ascii编码=True 可转义所有非 ASCII 字符。缩进为 0 时使用紧凑格式，
    正整数指定每级缩进的空格数。
    """
    文本 = json.dumps(
        data,
        ensure_ascii=ascii编码,
        indent=缩进 or None,
        separators=(",", ": " if 缩进 else ":"),
    )
    if html编码:
        文本 = 文本.translate(_HTML转义表)
    if 斜杠转义:
        文本 = 文本.replace("/", r"\/")
    return 文本


def json加载(data: str | bytes | bytearray) -> Any:
    """解析 JSON 字符串或字节数据。格式错误时抛出 JSONDecodeError。"""
    return json.loads(data)
