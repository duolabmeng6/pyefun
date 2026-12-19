"""gzip 格式的内存压缩。"""

import gzip


def gzip压缩(data: bytes, 压缩级别: int = 9) -> bytes:
    """在内存中生成带 gzip 头和校验信息的压缩数据。

    Args:
        data: 要压缩的原始字节。文本先用 `encode()` 转换。
        压缩级别: 通常传 0 到 9。0 仅封装，1 偏重速度，9 偏重压缩率。

    Examples:
        from pyefun.编码解码 import gzip压缩, gzip解压

        原文 = "今天晴天".encode("utf-8")
        压缩包 = gzip压缩(原文, 压缩级别=6)
        assert gzip解压(压缩包) == 原文
    """
    return gzip.compress(data, compresslevel=压缩级别)


def gzip解压(data: bytes) -> bytes:
    """解压 gzip 数据，损坏或截断时传播标准库异常。

    Args:
        data: 完整的 gzip 格式字节串，解压结果全部保存在内存中。

    Raises:
        BadGzipFile: gzip 文件头或校验信息无效。
        EOFError: 数据在压缩流结束前被截断。
    """
    return gzip.decompress(data)
