"""Pillow 图片编码、尺寸调整与截图。"""

import io
from pathlib import Path

from PIL import Image, ImageGrab

from pyefun.核心支持库._安全写入 import _安全覆盖


def image到字节集(image对象: Image.Image) -> bytes:
    """将图片编码为 PNG。

    Args:
        image对象: 要编码的 Pillow 图像对象。

    Returns:
        包含 PNG 文件头和图像数据的字节串。
    """
    with io.BytesIO() as 流:
        image对象.save(流, format="PNG")
        return 流.getvalue()


def image从字节集加载(图片字节集: bytes) -> Image.Image:
    """从已编码的图片字节解码，格式无效时抛出 OSError。

    Args:
        图片字节集: 包含文件头的图片字节串，可直接传入 image到字节集 的结果。

    Returns:
        从内存打开的 Pillow 图片。

    Raises:
        OSError: Pillow 无法识别图片格式。
    """
    return Image.open(io.BytesIO(图片字节集))


def 图片_修改尺寸(图片路径: str | Path, 保存地址: str | Path, 横: int = 100, 竖: int = 100) -> None:
    """按指定像素宽高重采样并保存。

    Args:
        图片路径: 要调整的原图路径。
        保存地址: 带扩展名的输出路径，已有文件将被覆盖。
        横: 输出宽度，以像素计。
        竖: 输出高度，以像素计。不会自动保持原图宽高比。
    """
    with Image.open(图片路径) as im:
        output = im.resize((横, 竖), Image.Resampling.LANCZOS)
    with _安全覆盖(保存地址) as 暂存:
        output.save(暂存)


def 图片_压缩(
    infile: str | Path, outfile: str | Path = "", mb: float = 150, step: int = 10, quality: int = 80
) -> str | Path | tuple[str | Path, float]:
    """保持尺寸，逐步降低编码质量直到小于等于目标 KiB 数或耗尽可用质量。

    部分图片格式会忽略质量参数。请检查实际文件大小，压缩后仍有可能超过目标。

    Args:
        infile: 原图文件路径。
        outfile: 需要压缩时写入的路径，同名文件会被覆盖。请使用支持质量参数的格式，例如 JPEG。
        mb: 目标大小，单位为 KiB，每 KiB 等于 1024 字节。
        step: 每次尝试降低的质量值，必须为正整数。
        quality: 首次编码的质量值，范围为 0 到 100。

    Returns:
        原图已达标时直接返回原路径，不写文件。否则返回 (输出路径, 实际大小)，大小以 KiB 计。

    Raises:
        ValueError: 步长不为正数、初始质量超出范围，或需压缩时没有提供输出路径。
    """
    if step <= 0 or not 0 <= quality <= 100:
        raise ValueError("step 应为正数，quality 应在 0 到 100 之间")
    if Path(infile).stat().st_size / 1024 <= mb:
        return infile
    if not outfile:
        raise ValueError("压缩时必须传入 outfile")
    with Image.open(infile) as im:
        output = im.copy()
    with _安全覆盖(outfile) as 暂存:
        for q in range(quality, -1, -step):
            output.save(暂存, quality=q)
            size = 暂存.stat().st_size / 1024
            # Pillow 的 PNG 编码器忽略 quality，重试只会写出相同的文件。
            if size <= mb or 暂存.suffix.lower() == ".png":
                break
    return outfile, size


def 截图_取当前屏幕(图片路径: str | Path = "picture.jpg") -> None:
    """截取当前桌面并写入指定路径，需要系统授权与图形会话。

    Args:
        图片路径: 截图的保存位置，默认写入当前目录的 picture.jpg，已有文件会被覆盖。
    """
    with ImageGrab.grab() as pic, _安全覆盖(图片路径) as 暂存:
        pic.save(暂存)
