"""可选 Matplotlib 图表。无桌面的环境请设置显示为 False，并在运行前选择非交互后端。"""

from __future__ import annotations

import io
import random
from collections.abc import Sequence

import matplotlib.pyplot as plt
import numpy as np

from pyefun.核心支持库.公用函数 import 异常处理返回类型逻辑型

图表颜色 = """
#F0F8FF #FAEBD7 #00FFFF #7FFFD4 #F0FFFF #F5F5DC #FFE4C4 #FFEBCD #8A2BE2 #A52A2A #DEB887 #5F9EA0
#7FFF00 #D2691E #FF7F50 #6495ED #FFF8DC #DC143C #00FFFF #008B8B #B8860B #A9A9A9 #006400 #BDB76B
#8B008B #556B2F #FF8C00 #9932CC #8B0000 #E9967A #8FBC8F #483D8B #2F4F4F #00CED1 #9400D3 #FF1493
#00BFFF #696969 #1E90FF #B22222 #FFFAF0 #228B22 #FF00FF #DCDCDC #F8F8FF #FFD700 #DAA520 #808080
#008000 #ADFF2F #F0FFF0 #FF69B4 #CD5C5C #4B0082 #F0E68C #E6E6FA #FFF0F5 #7CFC00 #FFFACD #ADD8E6
#F08080 #E0FFFF #90EE90 #D3D3D3 #FFB6C1 #FFA07A #20B2AA #87CEFA #778899 #B0C4DE #00FF00 #32CD32
#FAF0E6 #FF00FF #800000 #66CDAA #BA55D3 #9370DB #3CB371 #7B68EE #00FA9A #48D1CC #C71585 #191970
#F5FFFA #FFE4E1 #FFE4B5 #FFDEAD #FDF5E6 #808000 #6B8E23 #FFA500 #FF4500 #DA70D6 #EEE8AA #98FB98
#AFEEEE #DB7093 #FFEFD5 #FFDAB9 #CD853F #FFC0CB #DDA0DD #B0E0E6 #800080 #FF0000 #BC8F8F #4169E1
#8B4513 #FA8072 #FAA460 #2E8B57 #FFF5EE #A0522D #C0C0C0 #87CEEB #6A5ACD #708090 #FFFAFA #00FF7F
#4682B4 #D2B48C #008080 #D8BFD8 #FF6347 #40E0D0 #EE82EE #F5DEB3 #F5F5F5 #FFFF00 #9ACD32
""".split()


def _输出(
    图: 圆饼图 | 柱状图 | 横向柱状图 | 重叠柱状图 | 折线图,
    画布: plt.Figure,
    保存地址: str,
    显示: bool,
) -> bytes:
    """先按文件扩展名保存，再按需显示。返回值始终由原画布编码为 PNG。"""
    if 保存地址:
        图.plt.savefig(保存地址)
    if 显示:
        图.plt.show()
    with io.BytesIO() as 缓冲:
        画布.savefig(缓冲, format="png")
        return 缓冲.getvalue()


def _标注坐标(图: 柱状图 | 横向柱状图 | 重叠柱状图 | 折线图, 显示图例: bool = False) -> None:
    """横向柱状图沿用不显示图例的行为。"""
    if 显示图例:
        图.plt.legend(loc="upper right")
    图.plt.ylabel(图.纵向标题)
    图.plt.xlabel(图.横向标题)
    图.plt.title(图.标题, fontdict={"fontsize": 图.标题字体大小})


def _准备序列(图: 柱状图 | 重叠柱状图 | 折线图, 示例末值: int = 3) -> Sequence[str]:
    """仅在标签和数值均为空时填示例。名称保留在实例内，随机颜色只用于本次绘制。"""
    if not 图.标签列表 and not 图.数值列表:
        图.标签列表 = ["a", "b", "c", "d", "e"]
        图.数值列表 = [[33, 25, 15, 10, 示例末值], [13, 15, 13, 5, 8]]
    数量 = len(图.数值列表)
    if not 图.名称列表 or len(图.名称列表) < 数量:
        图.名称列表 = [f"名称{i}" for i in range(数量)]
    if not 图.颜色列表 or len(图.颜色列表) < 数量:
        return random.choices(图表颜色, k=数量)
    return 图.颜色列表


def _生成柱状图(图: 柱状图 | 重叠柱状图, 保存地址: str, 显示: bool, *, 重叠: bool) -> bytes:
    """并排图按柱宽偏移每组柱子，重叠图共用标签位置并允许省略柱宽。"""
    画布, _ = 图.plt.subplots(figsize=图.宽高 or None)
    try:
        颜色 = _准备序列(图, 示例末值=9 if 重叠 else 3)
        位置 = 图.np.arange(len(图.标签列表))
        for i, 数值 in enumerate(图.数值列表):
            参数 = {"tick_label": 图.标签列表} if i == 0 else {}
            if 图.显示项目名称:
                参数["label"] = 图.名称列表[i]
            if 重叠:
                if 图.柱宽:
                    参数["width"] = 图.柱宽
                图.plt.bar(图.标签列表, 数值, color=颜色[i], **参数)
                坐标 = 位置
            else:
                坐标 = 位置 + i * 图.柱宽
                图.plt.bar(坐标, 数值, width=图.柱宽, color=颜色[i], **参数)
            for x, y in zip(坐标, 数值):
                图.plt.text(x, y + 0.1, y, ha="center", va="bottom")
        if 重叠:
            图.plt.xticks(位置, 图.标签列表, rotation=0, fontsize=10)
        else:
            图.plt.xticks()
        _标注坐标(图, 图.显示项目名称)
        return _输出(图, 画布, 保存地址, 显示)
    finally:
        图.plt.close(画布)


class 圆饼图:
    """绘制占比图，起始角度按逆时针计算，宽高以英寸为单位。"""

    def __init__(
        self,
        标签列表: Sequence[str] = (),
        数值列表: Sequence[float] = (),
        颜色列表: Sequence[str] = (),
        间隔列表: Sequence[float] = (),
        起始角度: float = 90,
        数值显示距离: float = 0.6,
        保留小数位数: int = 2,
        阴影: bool = False,
        显示图例: bool = True,
        宽高: tuple[float, ...] = (),
    ) -> None:
        self.plt = plt
        self.标签列表 = 标签列表
        self.数值列表 = 数值列表
        self.颜色列表 = 颜色列表
        self.间隔列表 = 间隔列表
        self.起始角度 = 起始角度
        self.数值显示位置 = 数值显示距离
        self.保留小数位数 = 保留小数位数
        self.显示阴影 = 阴影
        self.宽高 = 宽高
        self.显示图例 = 显示图例

    @异常处理返回类型逻辑型
    def 生成(
        self, 保存地址: str = "", 显示: bool = True
    ) -> tuple[bytes, list[str], list[str]] | bool:
        """返回 PNG 字节、标签和百分比组成的元组，失败返回 False。"""
        fig, ax = self.plt.subplots(figsize=self.宽高 or None)
        try:
            if not self.标签列表 and (not self.数值列表):
                self.标签列表 = ["张三", "李四", "王五"]
                self.数值列表 = [111, 222, 333]
            数量 = len(self.标签列表)
            if not self.颜色列表 or len(self.颜色列表) < len(self.数值列表):
                颜色列表 = random.choices(图表颜色, k=数量)
            else:
                颜色列表 = self.颜色列表
            if not self.间隔列表 or len(self.间隔列表) < 数量:
                self.间隔列表 = [0 for i in range(数量)]
            patches, text1, text2 = self.plt.pie(
                self.数值列表,
                explode=self.间隔列表,
                labels=self.标签列表,
                colors=颜色列表,
                autopct="%.{}f%%".format(self.保留小数位数),
                shadow=self.显示阴影,
                startangle=self.起始角度,
                pctdistance=self.数值显示位置,
            )
            self.plt.axis("equal")
            if self.显示图例:
                self.plt.legend()
            data = _输出(self, fig, 保存地址, 显示)
            标签列表 = []
            比例列表 = []
            for x in range(len(text1)):
                标签列表.append(text1[x].get_text())
                比例列表.append(text2[x].get_text())
            return (data, 标签列表, 比例列表)
        finally:
            self.plt.close(fig)


class 柱状图:
    """以并排柱形展示多个数值序列。"""

    def __init__(
        self,
        宽高: tuple[float, ...] = (),
        标题: str = "",
        横向标题: str = "",
        纵向标题: str = "",
        标签列表: Sequence[str] = (),
        数值列表: Sequence[float] = (),
        名称列表: Sequence[str] = (),
        颜色列表: Sequence[str] = (),
        柱宽: float | None = 0.25,
        标题字体大小: int = 20,
        显示项目名称: bool = True,
    ) -> None:
        self.np = np
        self.plt = plt
        self.宽高 = 宽高
        self.标题 = 标题
        self.横向标题 = 横向标题
        self.纵向标题 = 纵向标题
        self.标签列表 = 标签列表
        self.数值列表 = [数值列表] if 数值列表 else []
        self.颜色列表 = 颜色列表
        self.名称列表 = 名称列表
        self.柱宽 = 柱宽
        self.显示项目名称 = 显示项目名称
        self.标题字体大小 = 标题字体大小

    @异常处理返回类型逻辑型
    def 加入新数值列表(self, 数值列表: Sequence[float]) -> None:
        """追加一组与标签顺序对应的数据。"""
        self.数值列表.append(数值列表)

    @异常处理返回类型逻辑型
    def 生成(self, 保存地址: str = "", 显示: bool = True) -> bytes | bool:
        """返回 PNG 字节，失败时返回 False。可选保存到文件或显示窗口。"""
        return _生成柱状图(self, 保存地址, 显示, 重叠=False)


class 横向柱状图:
    """以横向柱形展示各标签的数值。"""

    def __init__(
        self,
        宽高: tuple[float, ...] = (),
        标题: str = "",
        横向标题: str = "",
        纵向标题: str = "",
        标签列表: Sequence[str] = (),
        数值列表: Sequence[float] = (),
        颜色值: str = "",
        标题字体大小: int = 20,
        显示项目名称: bool = True,
    ) -> None:
        self.np = np
        self.plt = plt
        self.宽高 = 宽高
        self.标题 = 标题
        self.横向标题 = 横向标题
        self.纵向标题 = 纵向标题
        self.标签列表 = 标签列表
        self.数值列表 = 数值列表
        self.颜色 = 颜色值
        self.标题字体大小 = 标题字体大小

    @异常处理返回类型逻辑型
    def 生成(self, 保存地址: str = "", 显示: bool = True) -> bytes | bool:
        """返回 PNG 字节，失败时返回 False。可选保存到文件或显示窗口。"""
        fig, ax = self.plt.subplots(figsize=self.宽高 or None)
        try:
            if not self.颜色:
                self.颜色 = random.choice(图表颜色)
            if not self.标签列表 and (not self.数值列表):
                self.标签列表 = ["a", "b", "c", "d", "e"]
                self.数值列表 = [33, 25, 15, 10, 3]
            ax.barh(self.标签列表, self.数值列表, color=self.颜色)
            labels = ax.get_xticklabels()
            self.plt.setp(labels, rotation=0, horizontalalignment="right")
            for a, b in zip(self.标签列表, self.数值列表):
                self.plt.text(b + 1, a, b, ha="center", va="center")
            _标注坐标(self)
            return _输出(self, fig, 保存地址, 显示)
        finally:
            self.plt.close(fig)


class 重叠柱状图:
    """在同一坐标上按顺序叠加柱形。"""

    def __init__(
        self,
        宽高: tuple[float, ...] = (),
        标题: str = "",
        横向标题: str = "",
        纵向标题: str = "",
        标签列表: Sequence[str] = (),
        数值列表: Sequence[float] = (),
        名称列表: Sequence[str] = (),
        颜色列表: Sequence[str] = (),
        柱宽: float | None = None,
        标题字体大小: int = 20,
        显示项目名称: bool = True,
    ) -> None:
        self.np = np
        self.plt = plt
        self.宽高 = 宽高
        self.标题 = 标题
        self.横向标题 = 横向标题
        self.纵向标题 = 纵向标题
        self.标签列表 = 标签列表
        self.数值列表 = [数值列表] if 数值列表 else []
        self.颜色列表 = 颜色列表
        self.名称列表 = 名称列表
        self.柱宽 = 柱宽
        self.显示项目名称 = 显示项目名称
        self.标题字体大小 = 标题字体大小

    @异常处理返回类型逻辑型
    def 加入新数值列表(self, 数值列表: Sequence[float]) -> None:
        """追加一组与标签顺序对应的数据。"""
        self.数值列表.append(数值列表)

    @异常处理返回类型逻辑型
    def 生成(self, 保存地址: str = "", 显示: bool = True) -> bytes | bool:
        """返回 PNG 字节，失败时返回 False。可选保存到文件或显示窗口。"""
        return _生成柱状图(self, 保存地址, 显示, 重叠=True)


class 折线图:
    """按标签顺序绘制一个或多个折线序列。"""

    def __init__(
        self,
        宽高: tuple[float, ...] = (),
        标题: str = "",
        横向标题: str = "",
        纵向标题: str = "",
        标签列表: Sequence[str] = (),
        数值列表: Sequence[float] = (),
        名称列表: Sequence[str] = (),
        颜色列表: Sequence[str] = (),
        标题字体大小: int = 20,
        显示项目名称: bool = True,
        显示数值: bool = True,
        显示圆点: bool = True,
    ) -> None:
        self.np = np
        self.plt = plt
        self.宽高 = 宽高
        self.标题 = 标题
        self.横向标题 = 横向标题
        self.纵向标题 = 纵向标题
        self.标签列表 = 标签列表
        self.数值列表 = [数值列表] if 数值列表 else []
        self.颜色列表 = 颜色列表
        self.名称列表 = 名称列表
        self.显示项目名称 = 显示项目名称
        self.标题字体大小 = 标题字体大小
        self.显示数值 = 显示数值
        self.显示圆点 = 显示圆点

    @异常处理返回类型逻辑型
    def 加入新数值列表(self, 数值列表: Sequence[float]) -> None:
        """追加一组与标签顺序对应的数据。"""
        self.数值列表.append(数值列表)

    @异常处理返回类型逻辑型
    def 生成(self, 保存地址: str = "", 显示: bool = True) -> bytes | bool:
        """返回 PNG 字节，失败时返回 False。可选保存到文件或显示窗口。"""
        fig, ax = self.plt.subplots(figsize=self.宽高 or None)
        try:
            颜色列表 = _准备序列(self)
            for i in range(len(self.数值列表)):
                d = {}
                if self.显示项目名称:
                    d["label"] = self.名称列表[i]
                if self.显示圆点:
                    d["marker"] = "."
                self.plt.plot(
                    self.标签列表,
                    self.数值列表[i],
                    color=颜色列表[i],
                    linewidth=1,
                    mfc="w",
                    markersize=10,
                    mfcalt="b",
                    **d,
                )
                if self.显示数值:
                    for a, b in zip(self.标签列表, self.数值列表[i]):
                        self.plt.text(a, b, b, ha="center", va="bottom", fontsize=8)
            _标注坐标(self, self.显示项目名称)
            self.plt.grid(alpha=1, linestyle=":")
            return _输出(self, fig, 保存地址, 显示)
        finally:
            self.plt.close(fig)
