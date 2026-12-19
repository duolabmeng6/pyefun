"""使用 openpyxl 读写 XLSX 工作簿。"""

from __future__ import annotations

from os import PathLike
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.worksheet import Worksheet


def _取行列值(对象: Excel, 序号: int, *, 按行: bool) -> list[Any]:
    """沿工作表的一行或一列读取，只读工作表也只扫描一次。"""
    表 = 对象.st
    长度 = 表.max_column if 按行 else 表.max_row
    工作簿 = getattr(对象, "wb", None)
    # 普通模式逐格读取更快。自定义表和非法位置也交给原来的 cell 处理。
    if not (
        type(工作簿) is Workbook
        and 工作簿.read_only
        and any(表 is 页 for 页 in 工作簿.worksheets)
        and 长度
        and type(序号) is int
        and 序号 > 0
    ):
        if 按行:
            return [对象.st.cell(row=序号, column=i).value for i in range(1, 长度 + 1)]
        return [对象.st.cell(row=i, column=序号).value for i in range(1, 长度 + 1)]

    首行, 末行 = (序号, 序号) if 按行 else (1, 长度)
    首列, 末列 = (1, 长度) if 按行 else (序号, 序号)
    区域 = 表.iter_rows(min_row=首行, max_row=末行, min_col=首列, max_col=末列, values_only=True)
    内容 = [值 for 行 in 区域 for 值 in 行]
    # 只读模式可能跳过未写入文件的尾部空行。
    内容.extend([None] * (长度 - len(内容)))
    return 内容


class Excel:
    """读写 XLSX 文件。先打开或创建工作簿，行号和列号均从 1 开始。"""

    def 打开Excel(self, 文件路径: str | PathLike[str]) -> None:
        """载入工作簿并选择活动工作表。"""
        self.wb = load_workbook(filename=文件路径)
        self.st = self.wb.active

    def 创建空白工作簿(self) -> None:
        """创建带一张工作表的内存工作簿。"""
        self.wb = Workbook()
        self.st = self.wb.active

    def 置当前sheet名称(self, 名称: str) -> None:
        """修改当前工作表的标题。"""
        self.st.title = 名称

    def 取当前sheet对象(self) -> Worksheet:
        """返回当前的 openpyxl 工作表。"""
        return self.st

    def 取当前sheet名称(self) -> str:
        """返回当前工作表的标题。"""
        return self.st.title

    def 创建Sheet(self, 名称: str) -> None:
        """在末尾添加工作表并选中。"""
        self.st = self.wb.create_sheet(名称)

    def 取所有sheet名称(self) -> list[str]:
        """按工作簿顺序返回标题列表。"""
        return self.wb.sheetnames

    def 保存(self, 文件路径: str | PathLike[str]) -> None:
        """写入 XLSX 文件，覆盖同名文件。"""
        self.wb.save(文件路径)

    def 置当前sheet(self, 名称: str) -> None:
        """按名称选择工作表，名称不存在时抛出 KeyError。"""
        self.st = self.wb[名称]

    def 取某列的所有内容(self, 第几列: int) -> list[Any]:
        """按行返回指定列的值，空单元格用 None 表示。"""
        return _取行列值(self, 第几列, 按行=False)

    def 取某行的所有内容(self, 第几行: int) -> list[Any]:
        """按列返回指定行的值，空单元格用 None 表示。"""
        return _取行列值(self, 第几行, 按行=True)

    def 置图片(
        self,
        单元格位置: str = "A1",
        宽: int = 100,
        高: int = 100,
        图片路径: str | PathLike[str] = "",
    ) -> None:
        """用单元格地址作为图片锚点，宽高以像素为单位。"""
        img = Image(图片路径)
        img.width = 宽
        img.height = 高
        self.st.add_image(img, 单元格位置)

    def 置内容(self, 行: int, 列: int, 内容: Any) -> None:
        """向指定行列的单元格写入值。"""
        self.st.cell(row=行, column=列, value=内容)

    def 取内容(self, 行: int, 列: int) -> Any:
        """读取单元格的值，空单元格返回 None。"""
        return self.st.cell(row=行, column=列).value

    def 取行数(self) -> int:
        """返回已使用的最大行号。"""
        return self.st.max_row

    def 取列数(self) -> int:
        """返回已使用的最大列号。"""
        return self.st.max_column

    def 置列宽(self, 列: str, 宽度: float) -> None:
        """按列字母设置宽度，例如 A。"""
        self.st.column_dimensions[列].width = 宽度

    def 置行高(self, 行: int, 高度: float) -> None:
        """按行号设置高度，单位为磅。"""
        self.st.row_dimensions[行].height = 高度

    def 合并单元格(self, 范围: str = "A1:A10") -> None:
        """合并指定区域，仅保留左上角的值。"""
        self.st.merge_cells(范围)

    def 置单元格背景颜色(self, 行: int, 列: int, 颜色: str = "ffffff") -> None:
        """使用十六进制 RGB 颜色填充背景。"""
        fill = PatternFill(fill_type="solid", fgColor=颜色)
        self.st.cell(row=行, column=列).fill = fill

    def 置单元格对齐方式(self, 行: int, 列: int, 对齐方式: Alignment | None = None) -> None:
        """传入 Alignment 指定对齐方式，默认水平和垂直两端对齐。"""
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
        """设置字体、字号和颜色等格式。"""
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
        """按左、右、上、下顺序设置边框，默认黑色细线。"""
        border = Border(left=left, right=right, top=top, bottom=bottom)
        self.st.cell(row=行, column=列).border = border

    def 删除当前sheet(self, sheet名称: str | None = None) -> None:
        """删除指定表或当前表，移除最后一张工作表时抛出 ValueError。"""
        target = self.st if sheet名称 is None else self.wb[sheet名称]
        if len(self.wb.sheetnames) == 1:
            raise ValueError("工作簿必须至少保留一张工作表")
        self.wb.remove(target)
        if self.st is target:
            self.st = self.wb.worksheets[0]

    def 关闭(self) -> None:
        """释放工作簿资源，关闭前应自行保存。"""
        self.wb.close()
