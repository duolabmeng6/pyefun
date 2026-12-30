"""使用 requests 按块下载，支持进度回调或 tqdm 终端进度条。

分块写入成功后才替换目标文件。传输、写入或进度回调失败时保留原文件。
"""

import time
from collections.abc import Callable
from os import PathLike as _PathLike
from typing import BinaryIO

from pyefun.核心支持库._安全写入 import _安全覆盖


def _下载(
    url: str,
    保存地址: str | _PathLike[str],
    写入: Callable[[BinaryIO, bytes, int], None] | None = None,
    *,
    分块大小: int = 10240,
) -> bool:
    """确认响应成功并收完数据后再替换文件。"""
    import requests

    with requests.get(url, stream=True, timeout=30) as 响应:
        响应.raise_for_status()
        # urllib3 1.26 默认允许提前结束。在解压前核对 Content-Length。
        if getattr(响应.raw, "enforce_content_length", None) is False:
            响应.raw.enforce_content_length = True
        # iter_content 返回解压后的字节，压缩响应的 Content-Length 仅表示传输长度。
        总量 = 0
        if 写入 and 响应.headers.get("content-encoding", "").strip().lower() in ("", "identity"):
            总量 = int(响应.headers.get("content-length") or 0)
        with _安全覆盖(保存地址) as 暂存, 暂存.open("wb") as 文件:
            for 数据 in 响应.iter_content(chunk_size=分块大小):
                if not 数据:
                    continue
                if 写入 is None:
                    文件.write(数据)
                else:
                    写入(文件, 数据, 总量)
    return True


def 下载文件进度条(url: str, 保存地址: str) -> bool:
    """下载文件并显示字节进度。进度条需要 `pyefun[tools]` 中的 tqdm。

    Args:
        url: 传给 requests 的 HTTP 或 HTTPS 地址，连接和读取超时设为 30 秒。
        保存地址: 包含文件名的本地路径。父目录需已存在，已有文件将被覆盖。

    Returns:
        写入完成时返回 True。未安装 tqdm 时返回 False，不会发起请求。

    Raises:
        RequestException: 连接失败、请求超时或服务器返回 HTTP 错误状态。
        OSError: 无法打开目标文件或写入失败。
    """
    try:
        from tqdm import tqdm
    except ImportError:
        return False

    with tqdm(unit="B", unit_scale=True) as 进度:

        def 写入(文件: BinaryIO, 数据: bytes, 总量: int) -> None:
            """随每一块写入更新进度。"""
            进度.total = 总量 or None
            进度.update(文件.write(数据))

        return _下载(url, 保存地址, 写入)


def 下载文件(
    url: str, 保存地址: str, 回调函数: Callable[[int, float, float, float, int], None] | None = None
) -> bool:
    """覆盖下载，成功返回 True，网络与磁盘错误向上传播。

    每块写入后可回调百分比、已下载 MiB、总 MiB、平均 MiB/s、预计剩余秒数。
    未提供文件长度或服务器压缩传输时，百分比、总量和剩余秒数为 0。

    Args:
        url: 传给 requests 的 HTTP 或 HTTPS 地址，连接和读取超时设为 30 秒。
        保存地址: 包含文件名的本地路径。父目录需已存在，已有文件将被覆盖。
        回调函数: 按上述顺序接收五个进度值的函数。省略时静默下载，回调抛出的异常会中止下载。

    Raises:
        RequestException: 连接失败、请求超时或服务器返回 HTTP 错误状态。
        OSError: 无法打开目标文件或写入失败。
    """
    if 回调函数 is None:
        return _下载(url, 保存地址, 分块大小=64 * 1024)
    开始 = time.monotonic()

    def 写入(文件: BinaryIO, 数据: bytes, 总量: int) -> None:
        """以实际文件位置计算累计进度。"""
        文件.write(数据)
        if 回调函数:
            已下载 = 文件.tell()
            速率 = 已下载 / max(time.monotonic() - 开始, 1e-9)
            回调函数(
                min(100, 已下载 * 100 // 总量) if 总量 else 0,
                round(已下载 / 2**20, 2),
                round(总量 / 2**20, 2),
                round(速率 / 2**20, 2),
                max(0, int((总量 - 已下载) / 速率)),
            )

    return _下载(url, 保存地址, 写入)
