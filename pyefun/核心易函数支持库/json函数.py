"""JSON 编解码，沿用 pyefun 默认的中文输出和转义规则。"""

from __future__ import annotations

import json
from typing import Any

__all__ = ["json到文本", "json加载"]


def json到文本(
    data: Any,
    html编码: bool = True,
    ascii编码: bool = False,
    斜杠转义: bool = True,
    缩进: int = 0,
) -> str:
    """将 Python 对象编码为 JSON 文本，默认保留中文。

    Args:
        data: 要转换的对象，例如字典或列表。
        html编码: 是否转义小于号、大于号和 & 符号。
        ascii编码: 是否将中文等非 ASCII 字符转义。
        斜杠转义: 是否转义正斜杠。
        缩进: 每级缩进的空格数。填 0 时输出紧凑格式。

    Examples:
        from pyefun.数据处理 import json到文本, json加载

        订单 = {"商品": "铅笔", "数量": 3}
        文本 = json到文本(订单)
        assert 文本 == '{"商品":"铅笔","数量":3}'
        assert json加载(文本) == 订单
    """
    文本 = json.dumps(
        data,
        ensure_ascii=ascii编码,
        indent=缩进 or None,
        separators=(",", ": " if 缩进 else ":"),
    )
    if html编码:
        文本 = 文本.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    if 斜杠转义:
        文本 = 文本.replace("/", r"\/")
    return 文本


def json加载(data: str | bytes | bytearray) -> Any:
    """解析 JSON 文本或字节数据。

    Args:
        data: 包含完整 JSON 数据的字符串或字节序列。

    Returns:
        对应的 Python 对象，例如字典、列表或数字。

    Raises:
        JSONDecodeError: 输入不符合 JSON 语法。
    """
    return json.loads(data)
