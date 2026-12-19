"""zlib 格式的内存压缩。"""

import zlib


def zlib压缩(data: bytes) -> bytes:
    """使用 zlib 默认压缩级别返回字节串。"""
    return zlib.compress(data)


def zlib解压(data: bytes) -> bytes:
    """返回解压后的字节。格式错误或数据不完整时抛出 zlib.error。"""
    return zlib.decompress(data)
