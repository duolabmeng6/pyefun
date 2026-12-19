"""Pillow 图片编码、尺寸调整与截图。"""

import io
from pathlib import Path

from PIL import Image, ImageGrab


def image到字节集(image对象: Image.Image) -> bytes:
    """将图片编码为 PNG。"""
    with io.BytesIO() as 流:
        image对象.save(流, format="PNG")
        return 流.getvalue()


def image从字节集加载(图片字节集: bytes) -> Image.Image:
    """从已编码的图片字节解码，格式无效时抛出 OSError。"""
    return Image.open(io.BytesIO(图片字节集))


def 图片_修改尺寸(图片路径: str | Path, 保存地址: str | Path, 横: int = 100, 竖: int = 100) -> None:
    """按指定像素宽高重采样并保存。"""
    with Image.open(图片路径) as im:
        output = im.resize((横, 竖), Image.Resampling.LANCZOS)
    output.save(保存地址)


def 图片_压缩(
    infile: str | Path, outfile: str | Path = "", mb: float = 150, step: int = 10, quality: int = 80
) -> str | Path | tuple[str | Path, float]:
    """保持尺寸，逐步降低编码质量直到小于等于目标 KiB 数或耗尽可用质量。

    原图达标时直接返回输入路径。否则需传输出路径，返回路径和实际 KiB 数；
    并非所有格式都支持 quality 参数，可能达不到目标。
    """
    if step <= 0 or not 0 <= quality <= 100:
        raise ValueError("step 应为正数，quality 应在 0 到 100 之间")
    if Path(infile).stat().st_size / 1024 <= mb:
        return infile
    if not outfile:
        raise ValueError("压缩时必须传入 outfile")
    with Image.open(infile) as im:
        output = im.copy()
    for q in range(quality, -1, -step):
        output.save(outfile, quality=q)
        size = Path(outfile).stat().st_size / 1024
        if size <= mb:
            break
    return outfile, size


def 截图_取当前屏幕(图片路径: str | Path = "picture.jpg") -> None:
    """截取当前桌面并写入指定路径，需要系统授权与图形会话。"""
    with ImageGrab.grab() as pic:
        pic.save(图片路径)
