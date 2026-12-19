"""使用 requests 按块下载，支持进度回调或 tqdm 终端进度条。"""

import time
from collections.abc import Callable
from typing import BinaryIO


def _下载(url: str, 保存地址: str, 写入: Callable[[BinaryIO, bytes, int], None]) -> bool:
    """确认状态成功后才覆盖文件，流式写入中断时可能留下部分内容。"""
    import requests

    with requests.get(url, stream=True, timeout=30) as 响应:
        响应.raise_for_status()
        总量 = int(响应.headers.get("content-length") or 0)
        with open(保存地址, "wb") as 文件:
            for 数据 in 响应.iter_content(chunk_size=10240):
                if 数据:
                    写入(文件, 数据, 总量)
    return True


def 下载文件进度条(url: str, 保存地址: str) -> bool:
    """覆盖下载并显示字节进度。缺少 tqdm 返回 False，网络与磁盘错误向上传播。"""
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
    长度未知时百分比、总量和剩余秒数为 0。
    """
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
