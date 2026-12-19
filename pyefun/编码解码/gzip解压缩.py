"""gzip 格式的内存压缩。"""

import gzip


def gzip压缩(data: bytes, 压缩级别: int = 9) -> bytes:
    """返回 gzip 数据。级别 0 表示不压缩，9 表示最高压缩率。"""
    return gzip.compress(data, compresslevel=压缩级别)


def gzip解压(data: bytes) -> bytes:
    """解压 gzip 数据，损坏或截断时传播标准库异常。"""
    return gzip.decompress(data)
