"""Pillow 图片处理。"""

from __future__ import annotations

import base64
from io import BytesIO
from os import PathLike
from typing import Any, Self

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from ._字体 import _加载字体


class 图像操作PIL类(object):
    """包装 Pillow 图片。可传入文件路径或 Image 对象，变换通常直接更新当前对象。"""

    def __init__(self, obj: Any = None) -> None:
        """接收文件路径或已解码的图像对象，省略时可再调用创建空白图片。"""
        if isinstance(obj, (str, PathLike)):
            self.img = Image.open(obj)
        else:
            self.img = obj

    def 加载图片(self, image_path: str | PathLike[str]) -> None:
        """从文件加载 Pillow 图像。"""
        self.img = Image.open(image_path)

    def 加载图片从base64(self, base64_str: str | bytes) -> Self:
        """解码不带数据 URI 前缀的 Base64 文本或字节串。"""
        img_io = BytesIO(base64.b64decode(base64_str))
        self.img = Image.open(img_io)
        return self

    def 创建空白图片(self, w: int, h: int, color: tuple[int, int, int] = (255, 255, 255)) -> Self:
        """以像素宽高和 RGB 颜色创建图片，默认白底。"""
        self.img = Image.new("RGB", (w, h), color)
        return self

    def 绘制图片(
        self, img: Image.Image, x1: int = 0, y1: int = 0, w: int = 100, h: int = 100
    ) -> None:
        """在指定区域粘贴图片，w、h 为右下边界坐标。"""
        self.img.paste(img, (x1, y1, w, h))

    def 到数据(self) -> Any:
        """将图像转换为 NumPy 数组。"""
        import numpy as np

        return np.array(self.img)

    def 显示图片(self) -> Self:
        """用 OpenCV 窗口显示并等待按键，需要桌面版 OpenCV。"""
        import cv2
        import numpy as np

        # 灰度图只有两个维度，直接反转最后一维会把图片左右翻转。
        data = cv2.cvtColor(np.asarray(self.img.convert("RGB")), cv2.COLOR_RGB2BGR)
        cv2.imshow("show", data)
        cv2.waitKey(0)
        return self

    def 显示图片2(self) -> None:
        """用系统默认的图片查看器打开图片。"""
        self.img.show()

    def 剪裁(self, x1: int, y1: int, w: int, h: int) -> Self:
        """按左、上、右、下边界裁剪，不包含右侧和下侧边界。"""
        self.img = self.img.crop((x1, y1, w, h))
        return self

    def 保存为文件(self, path: str | PathLike[str]) -> Self:
        """按扩展名选择格式并覆盖已有文件。"""
        self.img.save(path)
        return self

    def 二值化(self, threshold: int = 127) -> Self:
        """按指定阈值将灰度图转为黑白图。"""
        self.img = self.img.convert("L")
        self.img = self.img.point(lambda x: 0 if x < threshold else 255, "1")
        return self

    def 绘制矩形(
        self,
        x1: int,
        y1: int,
        w: int,
        h: int,
        color: tuple[int, int, int] = (255, 0, 0),
        width: int = 1,
    ) -> Self:
        """按两个对角顶点绘制矩形边框。"""
        draw = ImageDraw.Draw(self.img)
        draw.rectangle((x1, y1, w, h), outline=color, width=width)
        return self

    def 绘制文本(
        self,
        text: str,
        x1: int,
        y1: int,
        color: tuple[int, int, int] = (255, 0, 0),
        font_size: int = 20,
        *,
        font: str | PathLike[str] | ImageFont.BaseImageFont | None = None,
    ) -> Self:
        """在指定位置绘制文本。默认优先使用微软雅黑，再尝试其他系统中文字体。

        font 可指定字体文件名、路径或 Pillow 字体对象。传入对象时沿用其字号，
        否则使用 font_size。指定的字体无法加载或找不到默认中文字体时抛出 OSError。
        """
        draw = ImageDraw.Draw(self.img)
        draw.text((x1, y1), text, color, _加载字体(font, font_size))
        return self

    def 绘制填充矩形(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        color: tuple[int, int, int] = (255, 0, 0),
        透明度: float = 0.5,
    ) -> Self:
        """按对角顶点绘制带填充的矩形。"""
        img_left = self.img.copy()
        draw_left = ImageDraw.Draw(img_left)
        draw_left.polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], outline=color, fill=color)
        self.img = Image.blend(self.img, img_left, 透明度)
        return self

    def 绘制多边形(
        self, points: list[tuple[int, int]], color: tuple[int, int, int] = (255, 0, 0)
    ) -> Self:
        """连接顶点序列并绘制闭合多边形轮廓。"""
        draw_left = ImageDraw.Draw(self.img)
        draw_left.polygon([tuple(p) for p in points], outline=color)
        return self

    def 绘制填充多边形(
        self,
        points: list[tuple[int, int]],
        color: tuple[int, int, int] = (255, 0, 0),
        透明度: float = 0.5,
    ) -> Self:
        """按顶点序列绘制带填充的多边形。"""
        img_left = self.img.copy()
        draw_left = ImageDraw.Draw(img_left)
        draw_left.polygon([tuple(p) for p in points], outline=color, fill=color)
        self.img = Image.blend(self.img, img_left, 透明度)
        return self

    def 到base64(self) -> str:
        """返回 JPEG 的 Base64 字符串。"""
        img_io = BytesIO()
        self.img.convert("RGB").save(img_io, "JPEG")
        img_io.seek(0)
        return base64.b64encode(img_io.getvalue()).decode()

    def 颜色翻转(self) -> Self:
        """保留旧行为，将图片转换为灰度图。"""
        self.img = self.img.convert("L")
        return self

    def 图像翻转左右(self) -> Self:
        """沿竖直中线左右镜像。"""
        self.img = self.img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        return self

    def 图像翻转上下(self) -> Self:
        """沿水平中线上下镜像。"""
        self.img = self.img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        return self

    def 图像翻转180(self) -> Self:
        """逆时针旋转 180 度。"""
        self.img = self.img.transpose(Image.Transpose.ROTATE_180)
        return self

    def 图像翻转90(self) -> Self:
        """逆时针旋转 90 度。"""
        self.img = self.img.transpose(Image.Transpose.ROTATE_90)
        return self

    def 图像翻转270(self) -> Self:
        """逆时针旋转 270 度。"""
        self.img = self.img.transpose(Image.Transpose.ROTATE_270)
        return self

    @property
    def 宽度(self) -> int:
        """返回像素宽度。"""
        return self.img.width

    @property
    def 高度(self) -> int:
        """返回像素高度。"""
        return self.img.height

    def 取所有颜色(self) -> list | None:
        """返回像素数量与颜色对，超过 256 种颜色时返回 None。"""
        return self.img.getcolors()

    def 绘制点(self, x1: int, y1: int, color: tuple[int, int, int] = (255, 0, 0)) -> Self:
        """按 RGB 颜色在指定坐标绘制点。"""
        draw = ImageDraw.Draw(self.img)
        draw.point((x1, y1), color)
        return self

    def 取颜色(self, x1: int, y1: int) -> Any:
        """获取指定像素的值。"""
        return self.img.getpixel((x1, y1))

    def 绘制圆形(
        self, x1: int, y1: int, r: int, color: tuple[int, int, int] = (255, 0, 0), width: int = 1
    ) -> Self:
        """以像素坐标和半径绘制圆周。"""
        draw = ImageDraw.Draw(self.img)
        draw.ellipse((x1 - r, y1 - r, x1 + r, y1 + r), outline=color, width=width)
        return self

    def 绘制填充圆形(
        self,
        x1: int,
        y1: int,
        r: int,
        color: tuple[int, int, int] = (255, 0, 0),
        透明度: float = 0.5,
    ) -> Self:
        """在图像上混合实心圆，透明度 1 表示完全覆盖。"""
        img_left = self.img.copy()
        draw_left = ImageDraw.Draw(img_left)
        draw_left.ellipse((x1 - r, y1 - r, x1 + r, y1 + r), outline=color, fill=color)
        self.img = Image.blend(self.img, img_left, 透明度)
        return self

    def 增强对比度(self, 增强倍数: float = 1.5) -> Self:
        """调整对比度，倍数 1 保持原样。"""
        self.img = ImageEnhance.Contrast(self.img).enhance(增强倍数)
        return self

    def 增强亮度(self, 增强倍数: float = 1.5) -> Self:
        """调整亮度，倍数 1 保持原样。"""
        self.img = ImageEnhance.Brightness(self.img).enhance(增强倍数)
        return self

    def 重置图片大小(self, 宽度: int, 高度: int) -> Self:
        """缩放到指定像素宽高。"""
        self.img = self.img.resize((宽度, 高度))
        return self

    def 缩放(self, 缩放倍数: float) -> Self:
        """按相同倍数调整宽高，像素数向零取整。"""
        self.img = self.img.resize(
            (int(self.img.width * 缩放倍数), int(self.img.height * 缩放倍数))
        )
        return self

    def 清晰度(self, 增减倍数: float = 1.5) -> Self:
        """调整锐度，倍数 1 保持原样。"""
        self.img = ImageEnhance.Sharpness(self.img).enhance(增减倍数)
        return self

    def 高斯模糊(self, 模糊半径: float = 10) -> Self:
        """按指定像素半径执行高斯模糊。"""
        self.img = self.img.filter(ImageFilter.GaussianBlur(模糊半径))
        return self

    def 边缘检测(self) -> Self:
        """使用 EDGE_ENHANCE_MORE 强化边缘。"""
        self.img = self.img.filter(ImageFilter.EDGE_ENHANCE_MORE)
        return self

    def 轮廓(self) -> Self:
        """应用 Pillow 轮廓滤镜。"""
        self.img = self.img.filter(ImageFilter.CONTOUR)
        return self
