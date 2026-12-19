"""十六进制转换，保留早期 binary 命名。"""

import binascii


def binary编码(data: str | bytes) -> bytes:
    """将字节或 UTF-8 文本转换为小写十六进制 ASCII 字节。

    Args:
        data: 原始字节或需要先按 UTF-8 编码的文本。每个字节转换为两个十六进制字符。

    Examples:
        from pyefun.编码解码 import binary编码, binary解码

        assert binary编码(b"ABC") == b"414243"
        assert binary解码("414243") == b"ABC"
    """
    return binascii.hexlify(data.encode() if isinstance(data, str) else data)


def binary解码(data: str | bytes) -> bytes:
    """还原十六进制数据，奇数长度或非十六进制字符会引发 binascii.Error。

    Args:
        data: 成对的十六进制数字，可传 ASCII 文本或字节串，省略空格与 `0x` 前缀。
    """
    return binascii.unhexlify(data)
