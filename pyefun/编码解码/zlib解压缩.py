"""zlib 格式的内存压缩。"""

import zlib


def zlib压缩(data: bytes) -> bytes:
    """使用 zlib 默认压缩级别返回字节串。

    Args:
        data: 待压缩的原始字节，输出可用 `zlib解压` 还原。
    """
    return zlib.compress(data)


def zlib解压(data: bytes) -> bytes:
    """返回解压后的字节。格式错误或数据不完整时抛出 zlib.error。

    Args:
        data: 完整的 zlib 压缩字节串。gzip 格式的数据请使用 `gzip解压`。
    """
    return zlib.decompress(data)
