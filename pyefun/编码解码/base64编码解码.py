"""使用标准 Base64 字母表编码。"""

import base64


def base64编码(data: str | bytes) -> str:
    """返回 Base64 文本。输入为字符串时先按 UTF-8 编码。"""
    return base64.b64encode(data.encode() if isinstance(data, str) else data).decode("ascii")


def base64解码(data: str | bytes) -> bytes:
    """还原字节。沿用 Python 宽松模式，忽略字母表外字符，填充错误抛出 binascii.Error。"""
    return base64.b64decode(data)
