"""使用 Matplotlib 和 NumPy 绘图，需安装 `pyefun[image]`。无桌面时请在导入前选择非交互后端，并用 `显示=False` 生成图片。"""

from __future__ import annotations

import io
import random
from collections.abc import Iterator as _Iterator
from collections.abc import Sequence
from contextlib import contextmanager as _contextmanager
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParamsDefault as _默认配置
from matplotlib.axes import Axes as _Axes
from matplotlib.figure import Figure as _Figure
from matplotlib.font_manager import fontManager
from matplotlib.text import Text
from matplotlib.transforms import offset_copy as _偏移

from pyefun.核心支持库._安全写入 import _安全覆盖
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


def _补充中文字体(画布: _Figure) -> None:
    """给当前图上的文字追加已安装的备用字体，保留用户首选字体和全局设置。"""
    候选 = (
        "Microsoft YaHei",
        "PingFang SC",
        "Noto Sans CJK SC",
        "Source Han Sans SC",
        "Noto Sans SC",
        "SimHei",
        "SimSun",
        "WenQuanYi Zen Hei",
        "Noto Sans CJK JP",
    )
    已安装 = {字体.name for 字体 in fontManager.ttflist}
    for 家族 in 候选:
        if 家族 in 已安装:
            for 标签 in 画布.findobj(Text):
                原字体 = 标签.get_fontfamily()
                if 家族 not in 原字体:
                    标签.set_fontfamily([*原字体, 家族])
            break


@_contextmanager
def _新画布(图: 圆饼图 | _坐标图) -> _Iterator[tuple[_Figure, _Axes]]:
    画布, 轴 = 图.plt.subplots(figsize=图.宽高 or None)
    try:
        yield 画布, 轴
    finally:
        图.plt.close(画布)


def _输出(
    图: 圆饼图 | _坐标图,
    画布: _Figure,
    保存地址: str,
    显示: bool,
) -> bytes:
    """先按文件扩展名保存，再按需显示。返回值始终由原画布编码为 PNG。"""
    _补充中文字体(画布)
    if isinstance(图, _坐标图):
        图._调整布局(画布)
    # 无交互时，保存的 PNG 和返回值可以共用同一次绘制。
    同步保存 = (
        not 显示 and isinstance(保存地址, (str, Path)) and Path(保存地址).suffix.lower() == ".png"
    )
    if 保存地址 and not 同步保存:
        图.plt.savefig(保存地址)
    if 显示:
        图.plt.show()
    with io.BytesIO() as 缓冲:
        画布.savefig(缓冲, format="png")
        数据 = 缓冲.getvalue()
    if 同步保存:
        with _安全覆盖(保存地址) as 暂存:
            暂存.write_bytes(数据)
    return 数据


class _坐标图:
    """同一份坐标轴设置供三种柱状图和折线图使用。"""

    标题字体大小: int

    def _设置坐标(
        self,
        宽高: tuple[float, ...],
        标题: str,
        横向标题: str,
        纵向标题: str,
        标签列表: Sequence[str],
    ) -> None:
        self.np, self.plt = np, plt
        self.宽高 = 宽高
        self.标题 = 标题
        self.横向标题, self.纵向标题 = 横向标题, 纵向标题
        self.标签列表 = 标签列表

    def _调整布局(self, 画布: _Figure) -> None:
        """在小图和长金额报表中为数值、刻度和轴标题留白。"""
        轴 = 画布.axes[0]
        最长 = max((len(项.get_text()) for 项 in 轴.texts), default=0)
        if isinstance(self, 横向柱状图):
            # 横向标注在柱端，每多一个字符按四分之一英寸估算两侧的留白。
            轴.margins(x=max(0.2, 最长 / (4 * 画布.get_figwidth())))
        if 画布.get_layout_engine() is not None:
            return
        小图 = (画布.get_size_inches() < _默认配置["figure.figsize"]).any()
        if 小图:
            if not isinstance(self, 横向柱状图):
                轴.margins(x=0.2, y=0.2)
            for 项 in 轴.texts:
                项.set_fontsize(min(项.get_fontsize(), 8))
        if 小图 or 最长 > 6:
            画布.tight_layout()
            # 排版已完成。部分版本会留下占位布局引擎，保存时因此多绘制一遍。
            画布.set_layout_engine(None)

    def _标注坐标(self, 轴: _Axes, 显示图例: bool = False) -> None:
        if 显示图例:
            轴.legend(loc="upper right")
        轴.set(xlabel=self.横向标题, ylabel=self.纵向标题)
        轴.set_title(self.标题, fontsize=self.标题字体大小)


def _准备序列(图: 柱状图 | 重叠柱状图 | 折线图, 示例末值: int = 3) -> Sequence[str]:
    """仅在标签和数值均为空时填示例。名称保留在实例内，随机颜色只用于本次绘制。"""
    if not 图.标签列表 and not 图.数值列表:
        图.标签列表 = ["a", "b", "c", "d", "e"]
        示例: list[Sequence[float]] = [[33, 25, 15, 10, 示例末值], [13, 15, 13, 5, 8]]
        图.数值列表 = 示例
    数量 = len(图.数值列表)
    if not 图.名称列表 or len(图.名称列表) < 数量:
        图.名称列表 = [f"名称{i}" for i in range(数量)]
    if not 图.颜色列表 or len(图.颜色列表) < 数量:
        return random.choices(图表颜色, k=数量)
    return 图.颜色列表


def _生成柱状图(图: 柱状图 | 重叠柱状图, 保存地址: str, 显示: bool, *, 重叠: bool) -> bytes:
    """并排图按柱宽偏移每组柱子，重叠图共用标签位置并允许省略柱宽。"""
    with _新画布(图) as (画布, 轴):
        颜色 = _准备序列(图, 示例末值=9 if 重叠 else 3)
        位置 = 图.np.arange(len(图.标签列表))
        组数 = len(图.数值列表)
        # 标注与柱端相隔两磅，不随数值单位改变。重叠图仍按组分配横坐标。
        上方 = _偏移(轴.transData, 画布, y=2, units="points")
        下方 = _偏移(轴.transData, 画布, y=-2, units="points")
        柱宽 = (图.柱宽 or 0.8) if 重叠 else 图.柱宽
        if 柱宽 is None:
            raise TypeError("并排柱状图需要指定柱宽")
        背景 = {"color": "white", "alpha": 0.9, "pad": 1} if 重叠 and 组数 > 1 else None
        for i, 数值 in enumerate(图.数值列表):
            # 重叠图的标注放在各组分得的柱宽中心，避免同高时相互遮挡。
            偏移 = (i + 0.5) / 组数 - 0.5 if 重叠 else i
            坐标 = 位置 + 偏移 * 柱宽
            轴.bar(
                图.标签列表 if 重叠 else 坐标,
                数值,
                width=柱宽,
                color=颜色[i],
                tick_label=图.标签列表 if i == 0 else None,
                label=图.名称列表[i] if 图.显示项目名称 else None,
            )
            # 零值也有标注，需要在零线两侧留白。
            if 0 in 数值:
                轴.use_sticky_edges = False
            for x, y in zip(坐标, 数值):
                方向, 变换 = ("bottom", 上方) if y >= 0 else ("top", 下方)
                轴.text(x, y, str(y), ha="center", va=方向, transform=变换, bbox=背景)
        轴.margins(y=0.2)
        if 重叠:
            轴.set_xticks(位置, 图.标签列表, rotation=0, fontsize=10)
        图._标注坐标(轴, 图.显示项目名称)
        return _输出(图, 画布, 保存地址, 显示)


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
        """设置饼图数据和百分比的显示方式。标签和数值都为空时，生成图片会用示例数据填充当前实例。

        Args:
            标签列表: 各扇区的名称，顺序与数值一一对应。
            数值列表: 各扇区的非负数值，总和应大于 0。绘制时换算为百分比。
            颜色列表: 依次指定每个扇区的颜色。为空或数量不足时整组随机选色。
            间隔列表: 每个扇区向外偏移的距离，以半径为单位。为空或数量不足时全设为 0。
            起始角度: 第一个扇区起始边相对水平向右的方向逆时针旋转的角度，单位为度。
            数值显示距离: 百分比文字与圆心的距离，以半径为单位，1 表示在圆周上。
            保留小数位数: 百分比文字的小数位数，填非负整数。
            阴影: 是否为饼图添加阴影。
            显示图例: 是否显示各扇区的名称图例。
            宽高: 画布的宽和高，单位为英寸，例如 `(8, 4)`。空元组沿用 Matplotlib 设置。
        """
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
        """按当前数据绘图，按需保存并显示，最后关闭画布。

        Args:
            保存地址: 保存图片的目标路径，文件格式由扩展名决定。留空时只在内存中生成。
            显示: 是否打开绘图窗口。只需要图片数据时可设为 False。

        Returns:
            成功时依次得到 PNG 字节、扇区名称列表和带百分号的占比文本列表。绘制或保存失败时返回 False。
        """
        with _新画布(self) as (fig, ax):
            if not self.标签列表 and (not self.数值列表):
                self.标签列表 = ["张三", "李四", "王五"]
                self.数值列表 = [111, 222, 333]
            数量 = len(self.标签列表)
            if not self.颜色列表 or len(self.颜色列表) < len(self.数值列表):
                颜色列表 = random.choices(图表颜色, k=数量)
            else:
                颜色列表 = self.颜色列表
            if not self.间隔列表 or len(self.间隔列表) < 数量:
                self.间隔列表 = [0] * 数量
            _, 标签, 比例 = self.plt.pie(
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
            return data, [项.get_text() for 项 in 标签], [项.get_text() for 项 in 比例]


class 柱状图(_坐标图):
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
        """设置柱状图的首组数据和显示样式。标签和数值都为空时，生成图片会用示例数据填充当前实例。

        Args:
            宽高: 画布的宽和高，单位为英寸，例如 `(8, 4)`。空元组沿用 Matplotlib 设置。
            标题: 绘制在图表上方的标题。
            横向标题: 横轴下方的说明，如月份或数量。
            纵向标题: 纵轴旁的说明，如数量或金额。
            标签列表: 横轴上依次显示的标签，每一组数值都应与标签一一对应。
            数值列表: 第一组数据，按标签顺序一项一个数值。更多组通过 `加入新数值列表` 追加。
            名称列表: 各组数据的图例名称。为空或数量不足时，整组改用名称0、名称1 等编号。
            颜色列表: 按数据组排列的颜色，如 `['navy', 'orange']`。为空或数量不足时整组随机选色。
            柱宽: 柱子的宽度，也是相邻数据组之间的横向偏移量。请传入正数。
            标题字体大小: 图表标题的字号，单位为磅。
            显示项目名称: 是否在右上角显示各组数据的图例。
        """
        self._设置坐标(宽高, 标题, 横向标题, 纵向标题, 标签列表)
        self.数值列表 = [数值列表] if 数值列表 else []
        self.颜色列表 = 颜色列表
        self.名称列表 = 名称列表
        self.柱宽 = 柱宽
        self.显示项目名称 = 显示项目名称
        self.标题字体大小 = 标题字体大小

    @异常处理返回类型逻辑型
    def 加入新数值列表(self, 数值列表: Sequence[float]) -> None:
        """追加一组与标签顺序对应的数据。

        Args:
            数值列表: 要追加的一整组数值，长度和排列顺序应与已有的标签对应。
        """
        self.数值列表.append(数值列表)

    @异常处理返回类型逻辑型
    def 生成(self, 保存地址: str = "", 显示: bool = True) -> bytes | bool:
        """按当前数据绘图，按需保存并显示，最后关闭画布。

        Args:
            保存地址: 保存图片的目标路径，文件格式由扩展名决定。留空时只在内存中生成。
            显示: 是否打开绘图窗口。只需要图片数据时可设为 False。

        Returns:
            即使另存为其他格式，返回的仍是 PNG 字节。绘制或保存失败时返回 False。
        """
        return _生成柱状图(self, 保存地址, 显示, 重叠=False)


class 横向柱状图(_坐标图):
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
        """设置横向柱形和各类别的名称。标签和数值都为空时，生成图片会用示例数据填充当前实例。

        Args:
            宽高: 画布的宽和高，单位为英寸，例如 `(8, 4)`。空元组沿用 Matplotlib 设置。
            标题: 绘制在图表上方的标题。
            横向标题: 横轴下方的说明，如月份或数量。
            纵向标题: 纵轴旁的说明，如数量或金额。
            标签列表: 纵轴上的类别名称，按数值列表的顺序排列。
            数值列表: 每个类别对应的横向柱长。
            颜色值: 所有柱子的共用颜色。留空时自动选择一种颜色。
            标题字体大小: 图表标题的字号，单位为磅。
            显示项目名称: 保留的兼容参数。当前横向柱状图不显示图例。
        """
        self._设置坐标(宽高, 标题, 横向标题, 纵向标题, 标签列表)
        self.数值列表 = 数值列表
        self.颜色 = 颜色值
        self.标题字体大小 = 标题字体大小

    @异常处理返回类型逻辑型
    def 生成(self, 保存地址: str = "", 显示: bool = True) -> bytes | bool:
        """按当前数据绘图，按需保存并显示，最后关闭画布。

        Args:
            保存地址: 保存图片的目标路径，文件格式由扩展名决定。留空时只在内存中生成。
            显示: 是否打开绘图窗口。只需要图片数据时可设为 False。

        Returns:
            即使另存为其他格式，返回的仍是 PNG 字节。绘制或保存失败时返回 False。
        """
        with _新画布(self) as (fig, ax):
            if not self.颜色:
                self.颜色 = random.choice(图表颜色)
            if not self.标签列表 and (not self.数值列表):
                self.标签列表 = ["a", "b", "c", "d", "e"]
                self.数值列表 = [33, 25, 15, 10, 3]
            柱子 = ax.barh(self.标签列表, self.数值列表, color=self.颜色)
            self.plt.xticks(rotation=0, ha="right")
            if 0 in self.数值列表:
                ax.use_sticky_edges = False
            ax.bar_label(柱子, labels=list(map(str, self.数值列表)), padding=3)
            self._标注坐标(ax)
            return _输出(self, fig, 保存地址, 显示)


class 重叠柱状图(_坐标图):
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
        """设置重叠柱状图的首组数据和显示样式。标签和数值都为空时，生成图片会用示例数据填充当前实例。

        Args:
            宽高: 画布的宽和高，单位为英寸，例如 `(8, 4)`。空元组沿用 Matplotlib 设置。
            标题: 绘制在图表上方的标题。
            横向标题: 横轴下方的说明，如月份或数量。
            纵向标题: 纵轴旁的说明，如数量或金额。
            标签列表: 横轴上依次显示的标签，每一组数值都应与标签一一对应。
            数值列表: 第一组数据，按标签顺序一项一个数值。更多组通过 `加入新数值列表` 追加。
            名称列表: 各组数据的图例名称。为空或数量不足时，整组改用名称0、名称1 等编号。
            颜色列表: 按数据组排列的颜色，如 `['navy', 'orange']`。为空或数量不足时整组随机选色。
            柱宽: 每个柱子的宽度。为 None 或 0 时采用 Matplotlib 默认柱宽，后画的柱子可能遮挡前面的柱子。
            标题字体大小: 图表标题的字号，单位为磅。
            显示项目名称: 是否在右上角显示各组数据的图例。
        """
        self._设置坐标(宽高, 标题, 横向标题, 纵向标题, 标签列表)
        self.数值列表 = [数值列表] if 数值列表 else []
        self.颜色列表 = 颜色列表
        self.名称列表 = 名称列表
        self.柱宽 = 柱宽
        self.显示项目名称 = 显示项目名称
        self.标题字体大小 = 标题字体大小

    @异常处理返回类型逻辑型
    def 加入新数值列表(self, 数值列表: Sequence[float]) -> None:
        """追加一组与标签顺序对应的数据。

        Args:
            数值列表: 要追加的一整组数值，长度和排列顺序应与已有的标签对应。
        """
        self.数值列表.append(数值列表)

    @异常处理返回类型逻辑型
    def 生成(self, 保存地址: str = "", 显示: bool = True) -> bytes | bool:
        """按当前数据绘图，按需保存并显示，最后关闭画布。

        Args:
            保存地址: 保存图片的目标路径，文件格式由扩展名决定。留空时只在内存中生成。
            显示: 是否打开绘图窗口。只需要图片数据时可设为 False。

        Returns:
            即使另存为其他格式，返回的仍是 PNG 字节。绘制或保存失败时返回 False。
        """
        return _生成柱状图(self, 保存地址, 显示, 重叠=True)


class 折线图(_坐标图):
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
        """设置折线图的首组数据和显示样式。标签和数值都为空时，生成图片会用示例数据填充当前实例。

        Args:
            宽高: 画布的宽和高，单位为英寸，例如 `(8, 4)`。空元组沿用 Matplotlib 设置。
            标题: 绘制在图表上方的标题。
            横向标题: 横轴下方的说明，如月份或数量。
            纵向标题: 纵轴旁的说明，如数量或金额。
            标签列表: 横轴上依次显示的标签，每一组数值都应与标签一一对应。
            数值列表: 第一组数据，按标签顺序一项一个数值。更多组通过 `加入新数值列表` 追加。
            名称列表: 各组数据的图例名称。为空或数量不足时，整组改用名称0、名称1 等编号。
            颜色列表: 按数据组排列的颜色，如 `['navy', 'orange']`。为空或数量不足时整组随机选色。
            标题字体大小: 图表标题的字号，单位为磅。
            显示项目名称: 是否在右上角显示各组数据的图例。
            显示数值: 是否在各数据点标出数值。
            显示圆点: 是否用圆点标记每个数据点。
        """
        self._设置坐标(宽高, 标题, 横向标题, 纵向标题, 标签列表)
        self.数值列表 = [数值列表] if 数值列表 else []
        self.颜色列表 = 颜色列表
        self.名称列表 = 名称列表
        self.显示项目名称 = 显示项目名称
        self.标题字体大小 = 标题字体大小
        self.显示数值 = 显示数值
        self.显示圆点 = 显示圆点

    @异常处理返回类型逻辑型
    def 加入新数值列表(self, 数值列表: Sequence[float]) -> None:
        """追加一组与标签顺序对应的数据。

        Args:
            数值列表: 要追加的一整组数值，长度和排列顺序应与已有的标签对应。
        """
        self.数值列表.append(数值列表)

    @异常处理返回类型逻辑型
    def 生成(self, 保存地址: str = "", 显示: bool = True) -> bytes | bool:
        """按当前数据绘图，按需保存并显示，最后关闭画布。

        Args:
            保存地址: 保存图片的目标路径，文件格式由扩展名决定。留空时只在内存中生成。
            显示: 是否打开绘图窗口。只需要图片数据时可设为 False。

        Returns:
            即使另存为其他格式，返回的仍是 PNG 字节。绘制或保存失败时返回 False。
        """
        with _新画布(self) as (fig, ax):
            颜色列表 = _准备序列(self)
            for i, 数值 in enumerate(self.数值列表):
                曲线 = ax.plot(
                    self.标签列表,
                    数值,
                    label=self.名称列表[i] if self.显示项目名称 else None,
                    marker="." if self.显示圆点 else None,
                    color=颜色列表[i],
                    linewidth=1,
                    mfc="w",
                    markersize=10,
                    mfcalt="b",
                )
                if self.显示数值:
                    横坐标 = np.asarray(曲线[0].get_xdata(orig=False))
                    for x, y in zip(横坐标, 数值):
                        ax.text(x, y, str(y), ha="center", va="bottom", fontsize=8)
            self._标注坐标(ax, self.显示项目名称)
            ax.grid(alpha=1, linestyle=":")
            return _输出(self, fig, 保存地址, 显示)
