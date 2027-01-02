"""使用 openpyxl 读写 XLSX 工作簿。"""

from __future__ import annotations

from contextlib import ExitStack
from datetime import datetime, timezone
from io import BytesIO
from itertools import repeat as _重复
from os import PathLike
from typing import Any
from weakref import ref
from zipfile import ZIP_DEFLATED, ZipFile

from openpyxl import Workbook
from openpyxl import load_workbook as load_workbook
from openpyxl.drawing.image import Image
from openpyxl.reader.excel import ExcelReader as _ExcelReader
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.writer.excel import ExcelWriter

from pyefun.核心支持库._安全写入 import _安全覆盖


def _读取工作簿(路径: str | PathLike[str], 只读: bool = False) -> Workbook:
    """openpyxl 3.1 读入图表页时遗漏了可见性，复用已解析的工作簿目录补齐。"""
    读取器 = _ExcelReader(路径, read_only=只读)
    try:
        读取器.read()
        if 图表页 := 读取器.wb.chartsheets:
            按名称 = {页.title: 页 for 页 in 图表页}
            for 记录 in 读取器.parser.sheets:
                if 记录.name in 按名称 and 记录.state is not None:
                    按名称[记录.name].sheet_state = 记录.state
        return 读取器.wb
    except BaseException:
        读取器.archive.close()
        raise


def _可流式读取(对象: Excel, 序号: int) -> bool:
    """自定义表和非法位置仍交给原来的 cell 接口处理。"""
    工作簿 = getattr(对象, "wb", None)
    return (
        type(工作簿) is Workbook
        and 工作簿.read_only
        and type(序号) is int
        and 序号 > 0
        and any(对象.st is 页 for 页 in 工作簿.worksheets)
    )


def _取行列值(对象: Excel, 序号: int, *, 按行: bool) -> list[Any]:
    """只读表首次测量范围时顺带取值，避免再次解压。"""
    流式 = _可流式读取(对象, 序号)
    内容 = None
    if (
        流式
        and 对象.st.max_column is None
        and 对象.st.max_row is None
        and type(对象).取列数 is Excel.取列数
        and type(对象).取行数 is Excel.取行数
    ):
        行数, 列数, 内容 = 对象._测量范围(序号, 按行=按行)
        长度 = 列数 if 按行 else 行数
    else:
        长度 = 对象.取列数() if 按行 else 对象.取行数()
    if not 长度 or not 流式:
        if 按行:
            return [对象.st.cell(row=序号, column=i).value for i in range(1, 长度 + 1)]
        return [对象.st.cell(row=i, column=序号).value for i in range(1, 长度 + 1)]

    if 内容 is None:
        首行, 末行 = (序号, 序号) if 按行 else (1, 长度)
        首列, 末列 = (1, 长度) if 按行 else (序号, 序号)
        区域 = 对象.st.iter_rows(
            min_row=首行, max_row=末行, min_col=首列, max_col=末列, values_only=True
        )
        内容 = [值 for 行 in 区域 for 值 in 行]
    # 只读模式可能跳过未写入文件的尾部空行。
    内容.extend(_重复(None, 长度 - len(内容)))
    return 内容


class Excel:
    """读写 XLSX 文件。先打开或创建工作簿，行号和列号均从 1 开始。"""

    def 打开Excel(self, 文件路径: str | PathLike[str]) -> None:
        """载入工作簿并选择活动工作表。

        活动页编号越界时，优先选中第一张可见数据表，其次选中可见图表页。
        载入和另存时保留独立图表页的隐藏状态。
        若当前是独立图表页，读写单元格前请用 `置当前sheet` 切到数据表。

        Args:
            文件路径: 已有 .xlsx 工作簿的路径。若要保留当前工作簿的修改，请先保存。

        Raises:
            FileNotFoundError: 指定路径没有文件。
            ValueError: 活动页编号越界且没有可见页。
        """
        工作簿 = _读取工作簿(文件路径)
        if 工作簿.active is None:
            for 页 in 工作簿.worksheets + 工作簿.chartsheets:
                if 页.sheet_state == "visible":
                    工作簿.active = 页
                    break
        当前页 = 工作簿.active
        if 当前页 is None:
            工作簿.close()
            raise ValueError("工作簿没有可见页")
        self.wb, self.st = 工作簿, 当前页

    def 创建空白工作簿(self) -> None:
        """创建带一张工作表的内存工作簿。"""
        self.wb = Workbook()
        self.st = self.wb.worksheets[0]

    def 置当前sheet名称(self, 名称: str) -> None:
        """修改当前工作表的标题。

        Args:
            名称: 新表名。与已有表名重复时，openpyxl 会自动追加数字。
        """
        self.st.title = 名称

    def 取当前sheet对象(self) -> Worksheet:
        """返回当前的 openpyxl 工作表。"""
        return self.st

    def 取当前sheet名称(self) -> str:
        """返回当前工作表的标题。"""
        return self.st.title

    def 创建Sheet(self, 名称: str) -> None:
        """在末尾添加工作表并选中。

        Args:
            名称: 新表名。与已有表名重复时，openpyxl 会自动追加数字。
        """
        self.st = self.wb.create_sheet(名称)

    def 取所有sheet名称(self) -> list[str]:
        """按工作簿顺序返回标题列表。"""
        return self.wb.sheetnames

    def 保存(self, 文件路径: str | PathLike[str]) -> None:
        """写入 XLSX 文件，保存成功后才替换同名文件。

        Args:
            文件路径: 写入 .xlsx 文件的路径。要保留原文件，请指定另一个名称。
        """
        with ExitStack() as 栈:
            # openpyxl 会关闭从 XLSX 读出的图片流。写入副本，成功和失败后都恢复原引用。
            for 表 in self.wb.worksheets:
                for 图片 in getattr(表, "_images", ()):
                    if isinstance(图片.ref, BytesIO):
                        栈.callback(setattr, 图片, "ref", 图片.ref)
                        图片.ref = BytesIO(图片.ref.getvalue())
            if hasattr(文件路径, "write") or self.wb.read_only:
                self.wb.save(文件路径)
                return
            if self.wb.write_only and not self.wb.worksheets:
                self.wb.create_sheet()
            # 写出中途异常也要关闭 ZIP，Windows 才能清理暂存目录。
            暂存 = 栈.enter_context(_安全覆盖(文件路径))
            归档 = 栈.enter_context(ZipFile(暂存, "w", ZIP_DEFLATED))
            self.wb.properties.modified = datetime.now(timezone.utc).replace(tzinfo=None)
            ExcelWriter(self.wb, 归档).write_data()

    def 置当前sheet(self, 名称: str) -> None:
        """按名称切换工作表。后续读写都作用于选中的表。

        Args:
            名称: 已有工作表的完整名称，区分大小写。

        Raises:
            KeyError: 没有找到同名工作表。
        """
        self.st = self.wb[名称]

    def 取某列的所有内容(self, 第几列: int) -> list[Any]:
        """按行返回指定列的值，空单元格用 None 表示。

        Args:
            第几列: 列号，从 1 开始，1 对应 A 列。

        Returns:
            从第一行到当前表最大行号的值列表，保留空位。
        """
        return _取行列值(self, 第几列, 按行=False)

    def 取某行的所有内容(self, 第几行: int) -> list[Any]:
        """按列返回指定行的值，空单元格用 None 表示。

        Args:
            第几行: 行号，从 1 开始。

        Returns:
            从 A 列到当前表最大列号的值列表，保留空位。
        """
        return _取行列值(self, 第几行, 按行=True)

    def 置图片(
        self,
        单元格位置: str = "A1",
        宽: int = 100,
        高: int = 100,
        图片路径: str | PathLike[str] = "",
    ) -> None:
        """使用 Pillow 读取图片，用单元格地址指定放置位置。

        Args:
            单元格位置: 图片左上角所在的单元格地址，例如 D3。默认 A1。
            宽: 显示宽度，单位为像素。
            高: 显示高度，单位为像素。
            图片路径: Pillow 可读取的图片文件路径。插图时必须提供。保存工作簿之前请勿移动或删除原图。
        """
        img = Image(图片路径)
        img.width = 宽
        img.height = 高
        self.st.add_image(img, 单元格位置)

    def 置内容(self, 行: int, 列: int, 内容: Any) -> None:
        """向当前工作表写入值。行列均从 1 开始，A1 对应 (1, 1)。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。
            内容: 写入的值，例如文本、数值或公式。传入 None 时保留原值。

        Examples:
            # 本例使用 openpyxl，可通过 pyefun[excel] 安装。
            from pyefun.excel import Excel

            表 = Excel()
            表.创建空白工作簿()
            表.置内容(1, 1, "商品")
            表.置内容(1, 2, "数量")
            表.置内容(2, 1, "铅笔")
            表.置内容(2, 2, 3)
            assert 表.取某行的所有内容(2) == ["铅笔", 3]
            assert 表.取某列的所有内容(2) == ["数量", 3]
            表.关闭()
        """
        self.st.cell(row=行, column=列, value=内容)

    def 取内容(self, 行: int, 列: int) -> Any:
        """读取指定行列的单元格。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。

        Returns:
            存储在单元格中的值。公式单元格返回公式文本，空单元格返回 None。
        """
        return self.st.cell(row=行, column=列).value

    _已测表 = None

    def _测量范围(
        self, 序号: int = 0, *, 按行: bool = False, 关键字: Any = None
    ) -> tuple[int, int, list[Any] | None]:
        """顺带读取指定行列，或在指定列找首个匹配行。复用尺寸时第三项为 None。"""
        if self._已测表 is not None and self._已测表() is self.st:
            return *self._范围, None
        行数 = 列数 = 1
        内容 = []
        for 行号, 行 in enumerate(self.st.iter_rows(values_only=True), 1):
            if not 行:
                continue
            行数 = 行号
            列数 = max(列数, len(行))
            if 关键字 is not None:
                if not 内容 and 序号 <= len(行) and 行[序号 - 1] == 关键字:
                    内容.extend(行)
            elif 按行 and 行号 == 序号:
                内容.extend(行)
            elif 序号 and not 按行:
                # 见到后续数据才补中间空行，工作表末尾的空行不计入范围。
                if 空行数 := 行号 - 1 - len(内容):
                    内容.extend(_重复(None, 空行数))
                内容.append(行[序号 - 1] if 序号 <= len(行) else None)
        self._范围 = 行数, 列数
        self._已测表 = ref(self.st)
        return 行数, 列数, 内容

    def 取行数(self) -> int:
        """返回已使用的最大行号。"""
        行数 = self.st.max_row
        return self._测量范围()[0] if 行数 is None else 行数

    def 取列数(self) -> int:
        """返回已使用的最大列号。"""
        列数 = self.st.max_column
        return self._测量范围()[1] if 列数 is None else 列数

    def 置列宽(self, 列: str, 宽度: float) -> None:
        """按列字母设置宽度，例如 A。

        Args:
            列: 列字母，例如 A 或 AA。
            宽度: 按默认字体估算的字符宽度，例如 12.5。
        """
        self.st.column_dimensions[列].width = 宽度

    def 置行高(self, 行: int, 高度: float) -> None:
        """按行号设置高度，单位为磅。

        Args:
            行: 行号，从 1 开始。
            高度: 行高，单位为磅，例如 18。
        """
        self.st.row_dimensions[行].height = 高度

    def 合并单元格(self, 范围: str = "A1:A10") -> None:
        """合并指定区域，仅保留左上角的值。

        Args:
            范围: 含起止单元格的矩形地址，例如 A1:C2。默认 A1:A10。
        """
        self.st.merge_cells(范围)

    def 置单元格背景颜色(self, 行: int, 列: int, 颜色: str = "ffffff") -> None:
        """使用十六进制 RGB 颜色填充背景。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。
            颜色: 填充色，六位十六进制 RGB 字符串，省略井号，例如 FFCC00，默认白色。
        """
        fill = PatternFill(fill_type="solid", fgColor=颜色)
        self.st.cell(row=行, column=列).fill = fill

    def 置单元格对齐方式(self, 行: int, 列: int, 对齐方式: Alignment | None = None) -> None:
        """传入 Alignment 指定对齐方式，默认水平和垂直两端对齐。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。
            对齐方式: openpyxl.styles.Alignment 对象。传入 None 时两个方向均采用两端对齐。
        """
        self.st.cell(row=行, column=列).alignment = (
            对齐方式
            if 对齐方式 is not None
            else Alignment(horizontal="justify", vertical="justify")
        )

    def 置单元格字体风格(
        self,
        行: int,
        列: int,
        字体名称: str = "微软雅黑",
        字体大小: float = 11,
        加粗: bool = False,
        斜体: bool = False,
        删除线: bool = False,
        颜色: str = "ffffff",
    ) -> None:
        """设置字体、字号和颜色等格式。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。
            字体名称: 显示文本的字体名称，如宋体。
            字体大小: 字号，单位为磅。
            加粗: 是否使用粗体。
            斜体: 是否倾斜文字。
            删除线: 是否在文字中间加删除线。
            颜色: 文字颜色，六位十六进制 RGB 字符串，省略井号，例如 FFCC00，默认白色。
        """
        font = Font(字体名称, size=字体大小, bold=加粗, italic=斜体, strike=删除线, color=颜色)
        self.st.cell(row=行, column=列).font = font

    def 置单元格边框(
        self,
        行: int,
        列: int,
        left: Side = Side(border_style="thin", color="000000"),
        right: Side = Side(border_style="thin", color="000000"),
        top: Side = Side(border_style="thin", color="000000"),
        bottom: Side = Side(border_style="thin", color="000000"),
    ) -> None:
        """按左、右、上、下顺序设置边框，默认黑色细线。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。
            left: 左边框的 openpyxl.styles.Side 对象，控制线型与颜色。
            right: 右边框的 openpyxl.styles.Side 对象，控制线型与颜色。
            top: 上边框的 openpyxl.styles.Side 对象，控制线型与颜色。
            bottom: 下边框的 openpyxl.styles.Side 对象，控制线型与颜色。
        """
        border = Border(left=left, right=right, top=top, bottom=bottom)
        self.st.cell(row=行, column=列).border = border

    def 删除当前sheet(self, sheet名称: str | None = None) -> None:
        """删除指定表或当前表，保留最后一张数据表和至少一个可见页。

        Args:
            sheet名称: 要删除的工作表名。省略时删除当前表，删除当前表后优先切换到剩余的第一张数据表。

        Raises:
            KeyError: 工作簿中没有指定名称的表。
            ValueError: 尝试删除最后一张数据表或唯一可见页。独立图表页不能代替数据表。
        """
        目标 = self.st if sheet名称 is None else self.wb[sheet名称]
        数据表 = self.wb.worksheets
        其余页 = [页 for 页 in 数据表 + self.wb.chartsheets if 页 is not 目标]
        if not 其余页 or 数据表 == [目标]:
            raise ValueError("工作簿必须至少保留一张工作表")
        if not any(页.sheet_state == "visible" for 页 in 其余页):
            raise ValueError("工作簿必须至少保留一个可见页")
        self.wb.remove(目标)
        if self.st is 目标:
            self.置当前sheet(其余页[0].title)

    def 关闭(self) -> None:
        """释放工作簿资源，关闭前应自行保存。"""
        self.wb.close()
