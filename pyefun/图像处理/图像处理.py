"""OpenCV 图片处理。"""

from __future__ import annotations

import base64
from os import PathLike
from pathlib import Path
from typing import Any, Self

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ._字体 import _加载字体


class 图像操作类(object):
    """包装 OpenCV 数组，彩色像素按 BGR 顺序存储。裁剪、翻转和二值化返回新包装对象。"""

    def __init__(self, obj: Any = None) -> None:
        """接收文件路径或已解码的图像对象，省略时可再调用创建空白图片。"""
        if isinstance(obj, (str, PathLike)):
            self.加载图片从文件(obj)
        else:
            self.img = obj

    def 创建空白图片(
        self, 宽度: int, 高度: int, 颜色: tuple[int, int, int] = (255, 255, 255)
    ) -> Self:
        """以像素宽高和 RGB 颜色创建图片，默认白底。"""
        self.img = np.zeros((高度, 宽度, 3), np.uint8)
        self.img[:] = [颜色[2], 颜色[1], 颜色[0]]
        return self

    def 加载图片从文件(self, img_path: str | PathLike[str]) -> Self:
        """读取文件字节并解码，支持中文路径。"""
        data = np.fromfile(img_path, dtype=np.uint8)
        self.img = cv2.imdecode(data, cv2.IMREAD_ANYCOLOR)
        return self

    def 加载图片从字节集(self, img_bytes: bytes) -> Self:
        """解码图片文件的完整字节串。"""
        data = np.frombuffer(img_bytes, np.uint8)
        self.img = cv2.imdecode(data, cv2.IMREAD_ANYCOLOR)
        return self

    def 加载图片从base64(self, img_bytes: str | bytes) -> Self:
        """解码不带数据 URI 前缀的 Base64 文本或字节串。"""
        img_bytes = base64.b64decode(img_bytes)
        img_array = np.frombuffer(img_bytes, np.uint8)
        self.img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        return self

    def 加载图片从PIL(self, image: Image.Image) -> Self:
        """把 Pillow 图像转成 BGR 数组。"""
        self.img = cv2.cvtColor(np.asarray(image.convert("RGB")), cv2.COLOR_RGB2BGR)
        return self

    def 到base64(self) -> bytes:
        """返回 JPEG 的 Base64 字节串。"""
        _, img_encode = cv2.imencode(".jpg", self.img)
        base64_str = base64.b64encode(img_encode.tobytes())
        return base64_str

    def 到PIL(self) -> Image.Image:
        """将 BGR 图像转换为 Pillow RGB 图片。"""
        return Image.fromarray(cv2.cvtColor(self.img, cv2.COLOR_BGR2RGB))

    @property
    def 宽度(self) -> int:
        """返回像素宽度。"""
        return self.img.shape[1]

    @property
    def 高度(self) -> int:
        """返回像素高度。"""
        return self.img.shape[0]

    def 缩放(self, scale: float = 0.5) -> Self:
        """按相同倍数调整宽高，像素数向零取整。"""
        self.img = cv2.resize(
            self.img, (int(self.img.shape[1] * scale), int(self.img.shape[0] * scale))
        )
        return self

    def 图像翻转左右(self) -> 图像操作类:
        """沿竖直中线左右镜像。"""
        img = cv2.flip(self.img, 1)
        return 图像操作类(img)

    def 图像翻转上下(self) -> 图像操作类:
        """沿水平中线上下镜像。"""
        img = cv2.flip(self.img, 0)
        return 图像操作类(img)

    def 取颜色(self, x: int, y: int) -> Any:
        """返回灰度值或 BGR 像素。"""
        return self.img[y, x]

    def 绘制点(
        self, x: int, y: int, color: tuple[int, int, int] = (0, 0, 255), 粗细: int = 1
    ) -> Self:
        """按 RGB 颜色在指定坐标绘制点。"""
        color = (color[2], color[1], color[0])
        cv2.circle(self.img, (x, y), 0, color, 粗细)
        return self

    def 剪裁(self, x1: int, y1: int, x2: int, y2: int) -> 图像操作类:
        """按左、上、右、下边界裁剪，不包含右侧和下侧边界。"""
        if 0 > x1:
            x1 = 0
        if 0 > y1:
            y1 = 0
        if self.宽度 < x2:
            x2 = self.宽度
        if self.高度 < y2:
            y2 = self.高度
        if x2 < x1:
            raise IndexError("尺寸不对")
        if y2 < y1:
            raise IndexError("尺寸不对")
        return 图像操作类(self.img[y1:y2, x1:x2])

    def 保存为文件(self, path: str | PathLike[str] | None = None) -> Self:
        """按扩展名选择格式并覆盖已有文件。"""
        if path is None:
            raise ValueError("需要目标文件路径")
        target = Path(path)
        success, data = cv2.imencode(target.suffix, self.img)
        if not success:
            raise OSError(f"无法编码图片 {path}")
        target.write_bytes(data.tobytes())
        return self

    def 到字节集(self) -> bytes:
        """返回 PNG 图片字节串。"""
        return cv2.imencode(".png", self.img)[1].tobytes()

    def 显示图片(self) -> int:
        """用 OpenCV 窗口显示并等待按键，需要桌面版 OpenCV。"""
        cv2.imshow("show", self.img)
        cv2.moveWindow("show", 0, 0)
        on = cv2.waitKey(0)
        cv2.destroyAllWindows()
        return on

    def 二值化(self, threshold: int = 127) -> 图像操作类:
        """按指定阈值将灰度图转为黑白图。"""
        gray = self.img if self.img.ndim == 2 else cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY)
        ret, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
        return 图像操作类(binary)

    def 二值化自动(self) -> 图像操作类:
        """按邻域均值进行自适应二值化并锐化。"""
        img = self.img if self.img.ndim == 2 else cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY)
        img = cv2.adaptiveThreshold(img, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 27, 28)
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], np.float32)
        img = cv2.filter2D(img, -1, kernel=kernel)
        return 图像操作类(img)

    def 颜色翻转(self) -> 图像操作类:
        """返回逐位反色的新图。"""
        return 图像操作类(cv2.bitwise_not(self.img))

    def 绘制多边形(
        self,
        points: list[tuple[int, int]],
        color: tuple[int, int, int] = (255, 0, 0),
        粗细: int = 2,
    ) -> Self:
        """连接顶点序列并绘制闭合多边形轮廓。"""
        color = (color[2], color[1], color[0])
        cv2.polylines(self.img, [np.array(points, dtype=np.int32)], True, color, 粗细)
        return self

    def 绘制矩形(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        color: tuple[int, int, int] = (255, 0, 0),
        thickness: int = 1,
    ) -> Self:
        """按两个对角顶点绘制矩形边框。"""
        color = (color[2], color[1], color[0])
        cv2.rectangle(self.img, (x1, y1), (x2, y2), color, thickness)
        return self

    def 绘制文本(
        self,
        text: str,
        x: int,
        y: int,
        font: int = cv2.FONT_HERSHEY_SIMPLEX,
        fontScale: float = 0.5,
        color: tuple[int, int, int] = (255, 0, 0),
        thickness: int = 1,
    ) -> Self:
        """使用 OpenCV 字体绘制文本，中文请使用绘制文本汉字。"""
        cv2.putText(self.img, text, (x, y), font, fontScale, color[::-1], thickness)
        return self

    def 绘制文本汉字(
        self,
        text: str,
        x: int,
        y: int,
        color: tuple[int, int, int] = (255, 0, 0),
        font_size: int = 30,
        *,
        font: str | PathLike[str] | ImageFont.BaseImageFont | None = None,
    ) -> Self:
        """使用 RGB 颜色绘制中文。默认优先使用微软雅黑，再尝试其他系统中文字体。

        font 可指定字体文件名、路径或 Pillow 字体对象。传入对象时沿用其字号，
        否则使用 font_size。指定的字体无法加载或找不到默认中文字体时抛出 OSError。
        """
        img = self.到PIL()
        draw = ImageDraw.Draw(img)
        draw.text((x, y), text, color, font=_加载字体(font, font_size))
        self.img = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)
        return self

    def 绘制填充矩形(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        color: tuple[int, int, int] = (255, 0, 0),
        transparency: float = 0.5,
    ) -> Self:
        """按对角顶点填充矩形，transparency 为填充色占比，0 保留原图，1 完全覆盖。"""
        图层 = self.img.copy()
        cv2.rectangle(图层, (x1, y1), (x2, y2), color[::-1], -1)
        self.img = cv2.addWeighted(self.img, 1.0 - transparency, 图层, transparency, 0)
        return self

    def 绘制填充多边形(
        self,
        points: list[tuple[int, int]],
        color: tuple[int, int, int] = (255, 0, 0),
        transparency: float = 0.5,
    ) -> Self:
        """按顶点序列填充多边形，transparency 为填充色占比，0 保留原图，1 完全覆盖。"""
        图层 = self.img.copy()
        cv2.fillPoly(图层, [np.array(points, dtype=np.int32)], color[::-1])
        self.img = cv2.addWeighted(self.img, 1.0 - transparency, 图层, transparency, 0)
        return self
