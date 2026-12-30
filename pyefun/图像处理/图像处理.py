"""使用 OpenCV、NumPy 和 Pillow 处理图片。绘图时传 RGB，读取彩色像素时得到 BGR。"""

from __future__ import annotations

import base64
from contextlib import suppress as _suppress
from os import PathLike
from pathlib import Path
from typing import Any, Self

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pyefun.核心支持库._安全写入 import _安全覆盖

from ._字体 import _加载字体


class 图像操作类(object):
    """包装 OpenCV 数组，彩色像素按 BGR 顺序存储。裁剪、翻转和二值化返回新包装对象。裁剪区域与原图共享像素。"""

    def __init__(self, obj: Any = None) -> None:
        """接收文件路径或已解码的图像对象，省略时可再调用创建空白图片。

        Args:
            obj: 图片文件路径或 OpenCV 图像数组。传入已有数组时直接引用，绘制可能修改原数组。
        """
        if obj is not None and type(obj) is not np.ndarray and isinstance(obj, (str, PathLike)):
            self.加载图片从文件(obj)
        else:
            self.img = obj

    def 创建空白图片(
        self, 宽度: int, 高度: int, 颜色: tuple[int, int, int] = (255, 255, 255)
    ) -> Self:
        """以像素宽高和 RGB 颜色创建图片，默认白底。

        Args:
            宽度: 画布宽度，单位为像素。
            高度: 画布高度，单位为像素。
            颜色: 背景色，按红、绿、蓝顺序传入三个 0 到 255 的整数。

        Returns:
            修改后的当前对象。
        """
        self.img = np.zeros((高度, 宽度, 3), np.uint8)
        底色 = [颜色[2], 颜色[1], 颜色[0]]
        if 1 in self.img.shape:
            self.img[:] = 底色
        else:
            # 只对第一行逐像素填色，剩下的行整行复制。空画布的切片也有效。
            self.img[:1] = 底色
            self.img[1:] = self.img[:1]
        return self

    def 加载图片从文件(self, img_path: str | PathLike[str]) -> Self:
        """读取文件字节并解码，支持中文路径。

        Args:
            img_path: 支持中文名称的本地图片路径。

        Returns:
            当前对象。文件内容无法解码时，内部 img 可能为 None。

        Raises:
            FileNotFoundError: 指定的图片文件不存在。
        """
        data = np.fromfile(img_path, dtype=np.uint8)
        self.img = cv2.imdecode(data, cv2.IMREAD_ANYCOLOR)
        return self

    def 加载图片从字节集(self, img_bytes: bytes) -> Self:
        """解码图片文件的完整字节串。

        Args:
            img_bytes: 包含文件头的完整图片数据，如 PNG 或 JPEG 字节串。

        Returns:
            当前对象。无法识别图片格式时，内部 img 可能为 None。
        """
        data = np.frombuffer(img_bytes, np.uint8)
        self.img = cv2.imdecode(data, cv2.IMREAD_ANYCOLOR)
        return self

    def 加载图片从base64(self, img_bytes: str | bytes) -> Self:
        """解码不带数据 URI 前缀的 Base64 文本或字节串。

        Args:
            img_bytes: 图片文件的 Base64 编码。若从数据 URI 复制，只取逗号后的部分。

        Returns:
            当前对象。解码成功时得到 BGR 彩色图，透明通道会被丢弃。
        """
        img_array = np.frombuffer(base64.b64decode(img_bytes), np.uint8)
        self.img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        return self

    def 加载图片从PIL(self, image: Image.Image) -> Self:
        """把 Pillow 图像转成 BGR 数组。

        Args:
            image: Pillow 图像，会先转成 RGB 并丢弃透明通道。

        Returns:
            修改后的当前对象。
        """
        if image.mode != "RGB":
            image = image.convert("RGB")
        self.img = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
        return self

    def 到base64(self) -> bytes:
        """返回 JPEG 的 Base64 字节串。"""
        return base64.b64encode(cv2.imencode(".jpg", self.img)[1])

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
        """按相同倍数调整宽高，像素数向零取整。

        Args:
            scale: 宽高同时乘以此倍数，0.5 缩小一半。取整后宽高均须至少为 1 像素。

        Returns:
            修改后的当前对象。
        """
        self.img = cv2.resize(
            self.img, (int(self.img.shape[1] * scale), int(self.img.shape[0] * scale))
        )
        return self

    def 图像翻转左右(self) -> 图像操作类:
        """沿竖直中线左右镜像。"""
        return 图像操作类(cv2.flip(self.img, 1))

    def 图像翻转上下(self) -> 图像操作类:
        """沿水平中线上下镜像。"""
        return 图像操作类(cv2.flip(self.img, 0))

    def 取颜色(self, x: int, y: int) -> Any:
        """返回灰度值或 BGR 像素。

        Args:
            x: 像素横坐标，左边第一列为 0。
            y: 像素纵坐标，顶部第一行为 0。

        Returns:
            灰度图返回一个数值，彩色图返回蓝、绿、红顺序的数组元素。

        Raises:
            IndexError: 坐标超出数组可索引的范围。
        """
        return self.img[y, x]

    def 绘制点(
        self, x: int, y: int, color: tuple[int, int, int] = (0, 0, 255), 粗细: int = 1
    ) -> Self:
        """按 RGB 颜色在指定坐标绘制点。

        Args:
            x: 像素横坐标，左边第一列为 0。
            y: 像素纵坐标，顶部第一行为 0。
            color: 点的颜色，按 RGB 顺序传入三个 0 到 255 的整数。
            粗细: 笔画粗细，单位为像素。

        Returns:
            修改后的当前对象。
        """
        color = (color[2], color[1], color[0])
        cv2.circle(self.img, (x, y), 0, color, 粗细)
        return self

    def 剪裁(self, x1: int, y1: int, x2: int, y2: int) -> 图像操作类:
        """按左、上、右、下边界裁剪，不包含右侧和下侧边界。

        Args:
            x1: 左边界横坐标，负数按 0 处理。
            y1: 上边界纵坐标，负数按 0 处理。
            x2: 不包含的右边界，超过图片宽度时取宽度。
            y2: 不包含的下边界，超过图片高度时取高度。

        Returns:
            新的图像操作对象。底层切片与原图共享像素，就地绘制也会影响原图。

        Raises:
            IndexError: 边界修正后右边界小于左边界，或下边界小于上边界。
        """
        x1 = 0 if x1 < 0 else x1
        y1 = 0 if y1 < 0 else y1
        宽, 高 = self.宽度, self.高度
        x2 = 宽 if 宽 < x2 else x2
        y2 = 高 if 高 < y2 else y2
        if x2 < x1 or y2 < y1:
            raise IndexError("尺寸不对")
        return 图像操作类(self.img[y1:y2, x1:x2])

    def 保存为文件(self, path: str | PathLike[str] | None = None) -> Self:
        """按扩展名选择格式，保存成功后才替换已有文件。

        Args:
            path: 带格式扩展名的文件路径，例如 result.png。要保留原图，请使用新文件名。

        Returns:
            当前图像对象。

        Raises:
            ValueError: 省略路径或传入 None。
            OSError: 编码器返回失败，或文件无法写入。
        """
        if path is None:
            raise ValueError("需要目标文件路径")
        success, data = cv2.imencode(Path(path).suffix, self.img)
        if not success:
            raise OSError(f"无法编码图片 {path}")
        with _安全覆盖(path) as 暂存:
            暂存.write_bytes(data)
        return self

    def 到字节集(self) -> bytes:
        """返回 PNG 图片字节串。"""
        return cv2.imencode(".png", self.img)[1].tobytes()

    def 显示图片(self) -> int:
        """用 OpenCV 窗口显示并等待按键，需要桌面版 OpenCV。"""
        return self._预览(移至原点=True)

    def _预览(self, *, 移至原点: bool) -> int:
        cv2.imshow("show", self.img)
        try:
            if 移至原点:
                cv2.moveWindow("show", 0, 0)
            return cv2.waitKey(0)
        finally:
            # 用户可能已经点了关闭按钮。只清理预览，保留应用的其他窗口。
            with _suppress(cv2.error):
                cv2.destroyWindow("show")

    def 二值化(self, threshold: int = 127) -> 图像操作类:
        """按指定阈值将灰度图转为黑白图。

        Args:
            threshold: 灰度分界值。大于阈值的像素设为 255，等于或低于阈值的像素设为 0。

        Returns:
            包含单通道黑白图的新对象，原图保持不变。
        """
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
        """连接顶点序列并绘制闭合多边形轮廓。

        Args:
            points: 依次给出各顶点的 (横坐标, 纵坐标)，以左上角为 (0, 0)，末点自动连接首点。
            color: 轮廓颜色，按 RGB 顺序传入三个 0 到 255 的整数。
            粗细: 边线宽度，单位为像素。

        Returns:
            修改后的当前对象。
        """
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
        """按两个对角顶点绘制矩形边框。

        Args:
            x1: 左边界的横坐标，从 0 开始。
            y1: 上边界的纵坐标，从 0 开始。
            x2: 右下角横坐标，包含这一列。
            y2: 右下角纵坐标，包含这一行。
            color: 边框颜色，按 RGB 顺序传入三个 0 到 255 的整数。
            thickness: 边线宽度，单位为像素。传入负数会填满矩形。

        Returns:
            修改后的当前对象。
        """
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
        """使用 OpenCV 字体绘制文本，中文请使用绘制文本汉字。

        Args:
            text: 使用 OpenCV 内置字形绘制的文字。
            x: 文字左下角的横坐标，单位为像素。
            y: 文字基线的纵坐标，单位为像素。
            font: OpenCV 字体常量，默认 cv2.FONT_HERSHEY_SIMPLEX。
            fontScale: 相对于所选字体的缩放倍数。
            color: 文字颜色，按 RGB 顺序传入三个 0 到 255 的整数。
            thickness: 笔画粗细，单位为像素。

        Returns:
            修改后的当前对象。
        """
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

        Args:
            text: 要绘制的文字，需选用包含相应字形的字体。
            x: 文字起点的横坐标，从左往右以像素计。
            y: 文字锚点的纵坐标，从上往下以像素计。
            color: 文字颜色，按 RGB 顺序传入三个 0 到 255 的整数。
            font_size: 加载字体文件时使用的像素字号，传入字体对象时沿用对象的字号。
            font: 字体文件名、文件路径或已加载的 Pillow 字体对象，省略时查找系统中文字体。

        Returns:
            修改后的当前对象。

        Raises:
            OSError: 指定字体无法加载，或自动查找时没有可用的中文字体。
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
        """按两个对角顶点绘制矩形，并将填充色与原图混合。

        Args:
            x1: 左边界的横坐标，从 0 开始。
            y1: 上边界的纵坐标，从 0 开始。
            x2: 右下角横坐标，包含这一列。
            y2: 右下角纵坐标，包含这一行。
            color: 填充色，按 RGB 顺序传入三个 0 到 255 的整数。
            transparency: 填充色的混合权重。0 保留原图，0.5 各占一半，1 完全覆盖。

        Returns:
            修改后的当前对象。
        """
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
        """按顶点序列绘制多边形，并将填充色与原图混合。

        Args:
            points: 依次给出各顶点的 (横坐标, 纵坐标)，以左上角为 (0, 0)，末点自动连接首点。
            color: 填充色，按 RGB 顺序传入三个 0 到 255 的整数。
            transparency: 填充色的混合权重。0 保留原图，0.5 各占一半，1 完全覆盖。

        Returns:
            修改后的当前对象。
        """
        图层 = self.img.copy()
        cv2.fillPoly(图层, [np.array(points, dtype=np.int32)], color[::-1])
        self.img = cv2.addWeighted(self.img, 1.0 - transparency, 图层, transparency, 0)
        return self
