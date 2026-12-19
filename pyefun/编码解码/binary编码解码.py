"""十六进制转换，保留早期 binary 命名。"""

import binascii


def binary编码(data: str | bytes) -> bytes:
    """将字节或 UTF-8 文本转换为小写十六进制 ASCII 字节。"""
    return binascii.hexlify(data.encode() if isinstance(data, str) else data)


def binary解码(data: str | bytes) -> bytes:
    """还原十六进制数据，奇数长度或非十六进制字符会引发 binascii.Error。"""
    return binascii.unhexlify(data)
