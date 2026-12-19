"""使用标准 Base64 字母表编码。"""

import base64


def base64编码(data: str | bytes) -> str:
    """返回 Base64 文本。输入为字符串时先按 UTF-8 编码。

    Args:
        data: 要编码的原始字节或文本。使用标准 Base64 字母表。

    Examples:
        from pyefun.编码解码 import base64编码, base64解码

        编码结果 = base64编码("你好")
        assert 编码结果 == "5L2g5aW9"
        assert base64解码(编码结果).decode("utf-8") == "你好"
    """
    return base64.b64encode(data.encode() if isinstance(data, str) else data).decode("ascii")


def base64解码(data: str | bytes) -> bytes:
    """将标准 Base64 数据还原为字节，按 Python 默认宽松规则忽略字母表外字符。

    Args:
        data: 标准 Base64 的 ASCII 文本或对应字节，保留末尾的填充字符。

    Raises:
        Error: 填充不正确，可用 `binascii.Error` 捕获。
        ValueError: 字符串包含非 ASCII 字符。
    """
    return base64.b64decode(data)
