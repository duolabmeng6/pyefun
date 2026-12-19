"""Pillow 和 OpenCV 共用的中文字体选择。"""

from os import PathLike
from os.path import dirname

from PIL import ImageFont

_中文字体 = (
    "msyh.ttc",
    "NotoSansCJK-Regular.ttc",
    "PingFang.ttc",
    "SourceHanSansSC-Regular.otf",
    "NotoSansSC-Regular.ttf",
    "simhei.ttf",
    "simsun.ttc",
    "wqy-zenhei.ttc",
    "wqy-microhei.ttc",
)


def _加载字体(
    font: str | PathLike[str] | ImageFont.BaseImageFont | None, 字号: int
) -> ImageFont.BaseImageFont:
    """保留已加载字体的字号和字形。只有省略字体时才尝试系统中的其他字体。"""
    if isinstance(font, ImageFont.BaseImageFont):
        return font
    if font is not None:
        # truetype 找不到路径时会继续搜索同名文件，显式路径必须严格按原路径打开。
        try:
            if isinstance(font, PathLike) or dirname(font):
                return ImageFont.FreeTypeFont(font, 字号, encoding="utf-8")
            return ImageFont.truetype(font, 字号, encoding="utf-8")
        except OSError as 错误:
            raise OSError(f"无法加载字体 {font}，请检查 font= 指定的文件及格式") from 错误

    for 文件名 in _中文字体:
        try:
            if 文件名 == "NotoSansCJK-Regular.ttc":
                # 标准 Noto CJK 字体集的第 3 个字面为简体中文。
                return ImageFont.truetype(文件名, 字号, index=2, encoding="utf-8")
            return ImageFont.truetype(文件名, 字号, encoding="utf-8")
        except OSError:
            continue
    raise OSError("未找到可用的中文字体，请安装 Noto Sans CJK SC 或用 font= 指定中文字体文件")
