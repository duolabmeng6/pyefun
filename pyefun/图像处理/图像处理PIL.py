"""使用 Pillow 处理图片。`到数据` 另需 NumPy，`显示图片` 还需桌面版 OpenCV。`显示图片2` 调用系统图片查看器。"""

from __future__ import annotations

import base64
from io import BytesIO
from os import PathLike
from typing import Any, Self

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from pyefun.核心支持库._安全写入 import _安全覆盖

from ._字体 import _加载字体


class 图像操作PIL类(object):
    """包装 Pillow 图片。可传入文件路径或 Image 对象，变换通常直接更新当前对象。"""

    def __init__(self, obj: Any = None) -> None:
        """接收文件路径或已解码的图像对象，省略时可再调用创建空白图片。

        Args:
            obj: 图片路径或 Pillow 的 Image 对象。传入已有对象时直接引用，原地绘制会修改该图片。
        """
        if isinstance(obj, (str, PathLike)):
            self.img = Image.open(obj)
        else:
            self.img = obj

    def 加载图片(self, image_path: str | PathLike[str]) -> None:
        """从文件加载 Pillow 图像。

        Args:
            image_path: Pillow 能读取的本地图片路径。

        Raises:
            FileNotFoundError: 找不到指定图片。
            UnidentifiedImageError: Pillow 无法识别文件中的图片格式。
        """
        self.img = Image.open(image_path)

    def 加载图片从base64(self, base64_str: str | bytes) -> Self:
        """解码不带数据 URI 前缀的 Base64 文本或字节串。

        Args:
            base64_str: 图片文件的 Base64 编码。若从数据 URI 复制，只取逗号后的部分。

        Returns:
            修改后的当前对象。
        """
        img_io = BytesIO(base64.b64decode(base64_str))
        self.img = Image.open(img_io)
        return self

    def 创建空白图片(self, w: int, h: int, color: tuple[int, int, int] = (255, 255, 255)) -> Self:
        """以像素宽高和 RGB 颜色创建图片，默认白底。

        Args:
            w: 画布宽度，单位为像素。
            h: 画布高度，单位为像素。
            color: 背景色，按红、绿、蓝顺序传入三个 0 到 255 的整数。

        Returns:
            修改后的当前对象。
        """
        self.img = Image.new("RGB", (w, h), color)
        return self

    def 绘制图片(
        self, img: Image.Image, x1: int = 0, y1: int = 0, w: int = 100, h: int = 100
    ) -> None:
        """在指定区域粘贴图片，w、h 为右下边界坐标。

        Args:
            img: 待粘贴的 Pillow 图片，尺寸应为 (w - x1, h - y1)。
            x1: 左边界的横坐标，从 0 开始。
            y1: 上边界的纵坐标，从 0 开始。
            w: 右边界的横坐标，不计入选区。
            h: 下边界的纵坐标，不计入选区。

        Raises:
            ValueError: 源图片尺寸与目标区域大小不一致。
        """
        self.img.paste(img, (x1, y1, w, h))

    def 到数据(self) -> Any:
        """将图像转换为 NumPy 数组。"""
        import numpy as np

        return np.array(self.img)

    def 显示图片(self) -> Self:
        """用 OpenCV 窗口显示并等待按键，需要桌面版 OpenCV。"""
        from .图像处理 import 图像操作类

        图像操作类().加载图片从PIL(self.img)._预览(移至原点=False)
        return self

    def 显示图片2(self) -> None:
        """用系统默认的图片查看器打开图片。"""
        self.img.show()

    def 剪裁(self, x1: int, y1: int, w: int, h: int) -> Self:
        """裁剪当前图像，右边界和下边界不计入结果。参数 w 和 h 表示边界坐标。

        Args:
            x1: 左边界的横坐标，从 0 开始。
            y1: 上边界的纵坐标，从 0 开始。
            w: 右边界的横坐标，不计入选区。
            h: 下边界的纵坐标，不计入选区。

        Returns:
            裁剪后的当前对象。宽度为 w - x1，高度为 h - y1。

        Raises:
            ValueError: 右边界小于左边界，或下边界小于上边界。

        Examples:
            # 本例使用 Pillow，可通过 pyefun[image] 安装。
            from pyefun.图像处理 import 图像操作PIL类

            图 = 图像操作PIL类().创建空白图片(8, 6)
            图.绘制点(2, 1, (255, 0, 0))
            图.剪裁(2, 1, 6, 4)
            assert (图.宽度, 图.高度) == (4, 3)
            assert 图.取颜色(0, 0) == (255, 0, 0)
        """
        self.img = self.img.crop((x1, y1, w, h))
        return self

    def 保存为文件(self, path: str | PathLike[str]) -> Self:
        """按扩展名选择格式，保存成功后才替换已有文件。

        Args:
            path: 带格式扩展名的文件路径，例如 result.png。要保留原图，请使用新文件名。

        Returns:
            当前图像对象。

        Raises:
            ValueError: 无法从文件扩展名判断输出格式。
            OSError: 编码或写入图片失败。
        """
        with _安全覆盖(path) as 暂存:
            self.img.save(暂存)
        return self

    def 二值化(self, threshold: int = 127) -> Self:
        """按指定阈值将灰度图转为黑白图。

        Args:
            threshold: 灰度分界值。低于阈值的像素为黑色，等于或高于阈值的像素为白色。

        Returns:
            当前对象，图像切换到 Pillow 的 1 位黑白模式。
        """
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
        """按两个对角顶点绘制矩形边框。

        Args:
            x1: 左边界的横坐标，从 0 开始。
            y1: 上边界的纵坐标，从 0 开始。
            w: 右下角横坐标，包含这一列。
            h: 右下角纵坐标，包含这一行。
            color: 边框颜色，按 RGB 顺序传入三个 0 到 255 的整数。
            width: 边线宽度，单位为像素。

        Returns:
            修改后的当前对象。
        """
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

        Args:
            text: 要绘制的文字，需选用包含相应字形的字体。
            x1: 文字起点的横坐标，从左往右以像素计。
            y1: 文字锚点的纵坐标，从上往下以像素计。
            color: 文字颜色，按 RGB 顺序传入三个 0 到 255 的整数。
            font_size: 加载字体文件时使用的像素字号，传入字体对象时沿用对象的字号。
            font: 字体文件名、文件路径或已加载的 Pillow 字体对象，省略时查找系统中文字体。

        Returns:
            修改后的当前对象。

        Raises:
            OSError: 指定字体无法加载，或自动查找时没有可用的中文字体。
        """
        draw = ImageDraw.Draw(self.img)
        draw.text((x1, y1), text, color, _加载字体(font, font_size))
        return self

    def _填充(
        self,
        顶点: list[tuple[int, int]],
        颜色: tuple[int, int, int],
        透明度: float,
        *,
        圆形: bool = False,
    ) -> Self:
        # 在原坐标上绘制，保留 Pillow 对边界像素的取整以及外部持有的原图。
        图层 = self.img.copy()
        画笔 = ImageDraw.Draw(图层)
        绘制 = 画笔.ellipse if 圆形 else 画笔.polygon
        绘制(顶点, outline=颜色, fill=颜色)
        宽, 高 = 图层.size
        面积 = 宽 * 高
        if type(透明度) in (int, float) and 图层.mode in ("RGB", "RGBA", "L"):
            if 透明度 == 1:
                self.img = 图层
                return self
            # 小图直接混合更便宜。非整数坐标由 Pillow 自行取整。
            if (
                面积 >= 128 * 128
                and 0 < 透明度 < 1
                and all(type(v) is int for p in 顶点 for v in p)
            ):
                横, 纵 = zip(*顶点)
                左, 右 = max(0, min(横)), min(宽, max(横) + 1)
                上, 下 = max(0, min(纵)), min(高, max(纵) + 1)
                # 两块裁图和一块混合结果都要分配内存。只在小范围填色时裁剪。
                if 左 < 右 and 上 < 下 and (右 - 左) * (下 - 上) * 4 <= 面积:
                    框 = (左, 上, 右, 下)
                    图层.paste(Image.blend(self.img.crop(框), 图层.crop(框), 透明度), 框)
                    self.img = 图层
                    return self
        self.img = Image.blend(self.img, 图层, 透明度)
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
        """按对角顶点绘制带填充的矩形。

        Args:
            x1: 左边界的横坐标，从 0 开始。
            y1: 上边界的纵坐标，从 0 开始。
            x2: 右下角横坐标，包含这一列。
            y2: 右下角纵坐标，包含这一行。
            color: 填充色，按 RGB 顺序传入三个 0 到 255 的整数。
            透明度: 填充色的混合权重。0 保留原图，0.5 各占一半，1 完全覆盖。

        Returns:
            修改后的当前对象。
        """
        return self._填充([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], color, 透明度)

    def 绘制多边形(
        self, points: list[tuple[int, int]], color: tuple[int, int, int] = (255, 0, 0)
    ) -> Self:
        """连接顶点序列并绘制闭合多边形轮廓。

        Args:
            points: 依次给出各顶点的 (横坐标, 纵坐标)，以左上角为 (0, 0)，末点自动连接首点。
            color: 轮廓颜色，按 RGB 顺序传入三个 0 到 255 的整数。

        Returns:
            修改后的当前对象。
        """
        draw_left = ImageDraw.Draw(self.img)
        draw_left.polygon([tuple(p) for p in points], outline=color)
        return self

    def 绘制填充多边形(
        self,
        points: list[tuple[int, int]],
        color: tuple[int, int, int] = (255, 0, 0),
        透明度: float = 0.5,
    ) -> Self:
        """按顶点序列绘制带填充的多边形。

        Args:
            points: 依次给出各顶点的 (横坐标, 纵坐标)，以左上角为 (0, 0)，末点自动连接首点。
            color: 填充色，按 RGB 顺序传入三个 0 到 255 的整数。
            透明度: 填充色的混合权重。0 保留原图，0.5 各占一半，1 完全覆盖。

        Returns:
            修改后的当前对象。
        """
        顶点 = [p if isinstance(p, tuple) else tuple(p) for p in points]
        return self._填充(顶点, color, 透明度)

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
        """按 RGB 颜色在指定坐标绘制点。

        Args:
            x1: 像素横坐标，左边第一列为 0。
            y1: 像素纵坐标，顶部第一行为 0。
            color: 点的颜色，按 RGB 顺序传入三个 0 到 255 的整数。

        Returns:
            修改后的当前对象。
        """
        draw = ImageDraw.Draw(self.img)
        draw.point((x1, y1), color)
        return self

    def 取颜色(self, x1: int, y1: int) -> Any:
        """获取指定像素的值。

        Args:
            x1: 像素横坐标，左边第一列为 0。
            y1: 像素纵坐标，顶部第一行为 0。

        Returns:
            像素值由图像模式决定，RGB 图返回红、绿、蓝三元组，灰度图返回单个值。

        Raises:
            IndexError: 坐标超出图片可索引的范围。
        """
        return self.img.getpixel((x1, y1))

    def 绘制圆形(
        self, x1: int, y1: int, r: int, color: tuple[int, int, int] = (255, 0, 0), width: int = 1
    ) -> Self:
        """以像素坐标和半径绘制圆周。

        Args:
            x1: 圆心的横坐标，最左列为 0。
            y1: 圆心的纵坐标，最上行为 0。
            r: 圆的半径，单位为像素。
            color: 圆周颜色，按 RGB 顺序传入三个 0 到 255 的整数。
            width: 边线宽度，单位为像素。

        Returns:
            修改后的当前对象。
        """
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
        """在图像上混合实心圆，透明度 1 表示完全覆盖。

        Args:
            x1: 圆心的横坐标，最左列为 0。
            y1: 圆心的纵坐标，最上行为 0。
            r: 圆的半径，单位为像素。
            color: 填充色，按 RGB 顺序传入三个 0 到 255 的整数。
            透明度: 填充色的混合权重。0 保留原图，0.5 各占一半，1 完全覆盖。

        Returns:
            修改后的当前对象。
        """
        return self._填充([(x1 - r, y1 - r), (x1 + r, y1 + r)], color, 透明度, 圆形=True)

    def 增强对比度(self, 增强倍数: float = 1.5) -> Self:
        """调整对比度，倍数 1 保持原样。

        Args:
            增强倍数: 0 会得到均匀灰色，大于 1 会拉大明暗差异。

        Returns:
            修改后的当前对象。
        """
        self.img = ImageEnhance.Contrast(self.img).enhance(增强倍数)
        return self

    def 增强亮度(self, 增强倍数: float = 1.5) -> Self:
        """调整亮度，倍数 1 保持原样。

        Args:
            增强倍数: 0 得到黑图，0 到 1 之间变暗，大于 1 变亮。

        Returns:
            修改后的当前对象。
        """
        self.img = ImageEnhance.Brightness(self.img).enhance(增强倍数)
        return self

    def 重置图片大小(self, 宽度: int, 高度: int) -> Self:
        """缩放到指定像素宽高。

        Args:
            宽度: 目标宽度，以像素计。
            高度: 目标高度，以像素计。宽高比与原图不同时画面会拉伸。

        Returns:
            修改后的当前对象。
        """
        self.img = self.img.resize((宽度, 高度))
        return self

    def 缩放(self, 缩放倍数: float) -> Self:
        """按相同倍数调整宽高，像素数向零取整。

        Args:
            缩放倍数: 宽高同时乘以此倍数，0.5 缩小一半。取整后宽高均须至少为 1 像素。

        Returns:
            修改后的当前对象。
        """
        self.img = self.img.resize(
            (int(self.img.width * 缩放倍数), int(self.img.height * 缩放倍数))
        )
        return self

    def 清晰度(self, 增减倍数: float = 1.5) -> Self:
        """调整锐度，倍数 1 保持原样。

        Args:
            增减倍数: 0 得到平滑图像，大于 1 会增强细节边缘。

        Returns:
            修改后的当前对象。
        """
        self.img = ImageEnhance.Sharpness(self.img).enhance(增减倍数)
        return self

    def 高斯模糊(self, 模糊半径: float = 10) -> Self:
        """按指定像素半径执行高斯模糊。

        Args:
            模糊半径: 高斯核的标准差，以像素计。值越大，模糊越明显。

        Returns:
            修改后的当前对象。
        """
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
