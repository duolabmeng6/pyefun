"""通过 xlrd、xlwt 和 xlutils 读写旧版 XLS 文件。XLSX 请使用 excel_openpyxl。"""

from __future__ import annotations

from itertools import pairwise
from struct import pack, unpack_from
from typing import Any

import xlrd
import xlwt
from xlrd.biffh import XL_CONTINUE, XL_EOF, XL_OBJ
from xlutils.copy import copy

from pyefun.核心支持库._安全写入 import _安全覆盖

# 只认 xlwt 的 60 字节图片对象。除中间 16 字节的单元格定位外，固定字段应完全相同。
_图片头 = pack("<HHIHHH", XL_OBJ, 60, 1, 8, 1, 0x0614)
_图片尾 = pack("<17H", 0, 0, 0, 0, 0x0909, 0, 0xFF08, 1, 0, 9, 0, 0, 0, 0, 1, 0, 0)


def _位图末尾(数据: bytes, 位置: int, 末尾: int) -> int | None:
    """核对 IMDATA 中的 24 位位图头、四字节行对齐和每个续块，不带走其他记录。"""
    if 位置 + 24 > 末尾:
        return None
    类型, 来源, 大小, 头长, 宽, 高, 平面, 位深 = unpack_from("<HHIIHHHH", 数据, 位置 + 4)
    if (类型, 来源, 头长, 平面, 位深) != (9, 1, 12, 1, 24) or not 宽 or not 高:
        return None
    if 大小 != 12 + ((宽 * 3 + 3) // 4 * 4) * 高:
        return None
    预期, 剩余 = 0x007F, 大小 + 8
    while 剩余 and 位置 + 4 <= 末尾:
        编号, 长度 = unpack_from("<HH", 数据, 位置)
        if 编号 != 预期 or 长度 != min(剩余, 8224):
            return None
        位置 += 4 + 长度
        剩余 -= 长度
        预期 = XL_CONTINUE
    return 位置 if not 剩余 and 位置 <= 末尾 else None


def _收集位图(工作簿: xlrd.book.Book) -> dict[int, bytes]:
    """xlrd 读取单元格时会忽略位图，须在关闭源文件前按工作表保留完整记录。"""
    数据 = 工作簿.mem
    if 工作簿.biff_version != 80 or 数据 is None:
        return {}
    末尾 = min(len(数据), 工作簿.base + 工作簿.stream_len)
    # 标签顺序可以和文件中的顺序不同。先按偏移划分每张表，跳过不含位图的表。
    起点: list[int] = getattr(工作簿, "_sh_abs_posn", [])
    各表 = sorted((位置, 序号) for 序号, 位置 in enumerate(起点) if 0 <= 位置 < 末尾)
    各表.append((末尾, -1))
    图片 = {}
    for (位置, 序号), (末尾, _) in pairwise(各表):
        if 数据.find(_图片头, 位置, 末尾) < 0:
            continue
        记录 = []
        while 位置 + 4 <= 末尾:
            编号, 长度 = unpack_from("<HH", 数据, 位置)
            if 编号 == XL_EOF:
                break
            下条 = 位置 + 4 + 长度
            if (
                编号 == XL_OBJ
                and 数据[位置 : 位置 + 14] == _图片头
                and 数据[位置 + 30 : 下条] == _图片尾
                and (结束 := _位图末尾(数据, 下条, 末尾))
            ):
                记录.append(数据[位置:结束])
                下条 = 结束
            位置 = 下条
        if 记录:
            图片[序号] = b"".join(记录)
    return 图片


class Excel:
    """打开 XLS 格式工作簿，编辑模式使用可写副本。"""

    def 打开Excel(self, 文件路径: str, 编辑: bool = False, 保留样式: bool = False) -> None:
        """读取 XLS 工作簿，编辑和保留格式均默认关闭。

        Args:
            文件路径: 要读取的 .xls 文件路径。
            编辑: 设为 True 时创建可写副本。读取仍取自原始工作簿，查看改动需保存后重新打开。
            保留样式: 设为 True 时读取原有格式信息，便于复制工作簿时保留样式。

        Raises:
            FileNotFoundError: 没有找到指定文件。
        """
        # 早期的裸 BIFF 数据不支持延迟加载，xlwt 写出的 XLS 使用复合文档。
        复合文档 = hasattr(xlrd, "inspect_format") and xlrd.inspect_format(文件路径) == "xls"
        with xlrd.open_workbook(文件路径, formatting_info=保留样式, on_demand=复合文档) as 读:
            读.sheets()
            读.on_demand = False  # 已全部载入，复制时不能让 xlutils 卸载工作表。
            self._位图 = _收集位图(读)
        self.工作簿读操作 = 读
        # 只读打开或创建新副本失败时，保存都不能再写出上一份工作簿。
        if hasattr(self, "工作簿写操作"):
            del self.工作簿写操作
        self.sheetw = None
        self.编辑 = False
        if 编辑:
            self.工作簿写操作 = self.复制为写操作excel()
            self.编辑 = True

    def 复制为写操作excel(self) -> Excel写工作簿:
        """用当前读取的工作簿生成可写副本。"""
        wb = copy(self.工作簿读操作)
        for 序号, 记录 in self._位图.items():
            wb.get_sheet(序号)._Worksheet__bmp_rec = 记录
        return Excel写工作簿(wb)

    def 取sheet从索引(self, 索引: int) -> ExcelSheet:
        """按索引取 XLS 工作表，索引从 0 开始。

        Args:
            索引: 工作表的位置，0 对应第一张表。

        Returns:
            关联原始数据的工作表，编辑模式下还可写入副本。

        Raises:
            IndexError: 工作表索引超出范围。
        """
        sh = self.工作簿读操作.sheet_by_index(索引)
        if self.编辑:
            self.sheetw = self.工作簿写操作.wb.get_sheet(索引)
        return ExcelSheet(sh, sheetw=self.sheetw)

    def 取sheet从名称(self, 名称: str) -> ExcelSheet:
        """按表名定位工作表。

        Args:
            名称: 已有工作表的完整表名，区分大小写。

        Returns:
            关联原始数据的工作表，编辑模式下还可写入副本。

        Raises:
            XLRDError: 工作簿中没有指定表名。
        """
        sh = self.工作簿读操作.sheet_by_name(名称)
        if self.编辑:
            self.sheetw = self.工作簿写操作.wb.get_sheet(名称)
        return ExcelSheet(sheet=sh, sheetw=self.sheetw)

    def 取sheet数量(self) -> int:
        """返回工作表数量。"""
        return self.工作簿读操作.nsheets

    def 取sheet名称(self) -> list[str]:
        """按顺序返回所有表名。"""
        return self.工作簿读操作.sheet_names()

    def 保存(self, 文件路径: str) -> None:
        """将编辑副本写入 XLS 文件，覆盖同名文件。打开工作簿时需设置 编辑=True。

        Args:
            文件路径: 要写入的 .xls 文件路径。要保留原文件，请指定另一个名称。
        """
        self.工作簿写操作.保存(文件路径)


class ExcelSheet:
    """XLS 工作表，行、列从 0 开始。新建工作表只能写，未启用编辑时只能读。"""

    def __init__(
        self, sheet: xlrd.sheet.Sheet | None = None, sheetw: xlwt.Worksheet | None = None
    ) -> None:
        """关联 XLS 的读取对象和写入对象。仅读取文件时只需传入 sheet。

        Args:
            sheet: 读取原始数据用的 xlrd 工作表，新建可写表时可省略。
            sheetw: 写入数据用的 xlwt 工作表，只读时可省略。
        """
        self.sheet = sheet
        self.sheetw = sheetw

    def 取对象(self) -> xlrd.sheet.Sheet | None:
        """返回原始读取对象，新建表为 None。"""
        return self.sheet

    def 取行数(self) -> int:
        """读取有数据的行数。"""
        return self.sheet.nrows

    def 取列数(self) -> int:
        """读取最大列数。"""
        return self.sheet.ncols

    def 取名称(self) -> str:
        """返回表名。"""
        return self.sheet.name

    def 取行所有内容(self, 行: int) -> list[Any]:
        """按列读取指定行。

        Args:
            行: 行索引，0 对应第一行。

        Returns:
            从左到右排列的单元格值，普通空白格为空字符串。
        """
        return self.sheet.row_values(行)

    def 取列所有内容(self, 列: int) -> list[Any]:
        """按行读取指定列。

        Args:
            列: 列索引，0 对应 A 列。

        Returns:
            从上到下排列的单元格值，普通空白格为空字符串。
        """
        return self.sheet.col_values(列)

    def 取内容(self, 行: int, 列: int) -> Any:
        """按行列取单元格的值。

        Args:
            行: 行索引，0 对应第一行。
            列: 列索引，0 对应 A 列。

        Returns:
            原始工作表中的值，例如数字或文本。普通空白格返回空字符串。

        Raises:
            IndexError: 行或列索引超出已读取的数据范围。
        """
        return self.sheet.cell_value(行, 列)

    def 置内容(self, 行: int, 列: int, 内容: Any, 样式: xlwt.XFStyle | None = None) -> None:
        """向可写的 XLS 表中写入内容和可选样式。A1 对应 (0, 0)。

        Args:
            行: 行索引，0 对应第一行。
            列: 列索引，0 对应 A 列。
            内容: 待写入的数据，例如文本或数字。用 添加sheet() 新建的表不能重复写同一格。
            样式: 单元格格式，可用 创建Excel样式() 构造。省略时使用 xlwt 默认样式。
        """
        self.sheetw.write(行, 列, 内容, 样式 if 样式 is not None else xlwt.Style.default_style)

    def 置列宽(self, 列: int, 宽度: int) -> None:
        """设置列宽，单位为默认字体的字符宽度。

        Args:
            列: 列索引，0 对应 A 列。
            宽度: 按默认字体估算的字符宽度，写入时换算为 1/256 字符宽度单位。
        """
        self.sheetw.col(列).width = 宽度 * 256

    def 置行高(self, 行: int, 高度: int) -> None:
        """设置行高，单位为磅。

        Args:
            行: 行索引，0 对应第一行。
            高度: 行高，单位为磅，例如 18。
        """
        self.sheetw.row(行).height_mismatch = True
        self.sheetw.row(行).height = 高度 * 20

    def 置图片从文件(
        self,
        row: int,
        col: int,
        filename: str,
        x: int = 0,
        y: int = 0,
        scale_x: float = 1,
        scale_y: float = 1,
    ) -> None:
        """从 BMP 文件插图，x、y 为像素偏移量。

        Args:
            row: 图片左上角所在的行索引，0 对应第一行。
            col: 图片左上角所在的列索引，0 对应 A 列。
            filename: 未压缩的 24 位 BMP 图片路径。
            x: 距单元格左边缘的像素数。
            y: 距单元格上边缘的像素数。
            scale_x: 宽度缩放倍数，1 保持原宽。
            scale_y: 高度缩放倍数，1 保持原高。
        """
        self.sheetw.insert_bitmap(
            row=row, col=col, filename=filename, x=x, y=y, scale_x=scale_x, scale_y=scale_y
        )

    def 置图片从数据(
        self,
        row: int,
        col: int,
        data: bytes,
        x: int = 0,
        y: int = 0,
        scale_x: float = 1,
        scale_y: float = 1,
    ) -> None:
        """从 BMP 字节串插图，支持分方向缩放。

        Args:
            row: 图片左上角所在的行索引，0 对应第一行。
            col: 图片左上角所在的列索引，0 对应 A 列。
            data: 未压缩的 24 位 BMP 文件完整字节，包含文件头。
            x: 距单元格左边缘的像素数。
            y: 距单元格上边缘的像素数。
            scale_x: 宽度缩放倍数，1 保持原宽。
            scale_y: 高度缩放倍数，1 保持原高。
        """
        self.sheetw.insert_bitmap_data(
            row=row, col=col, data=data, x=x, y=y, scale_x=scale_x, scale_y=scale_y
        )


class Excel写工作簿:
    """封装 xlwt 工作簿。省略 wb 时创建独立实例。"""

    def __init__(self, wb: xlwt.Workbook | None = None) -> None:
        """为已有或新建的 XLS 工作簿提供写入接口。

        Args:
            wb: 已有的 xlwt 工作簿。省略时创建新的空工作簿。
        """
        self.wb = wb if wb is not None else xlwt.Workbook()

    def 添加sheet(self, 名称: str) -> ExcelSheet:
        """按名称新增可写工作表。

        Args:
            名称: 新工作表的名称，最多 31 个字符。忽略大小写后仍须与已有表名不同。

        Returns:
            新建的可写工作表，行列索引从 0 开始。
        """
        sh = self.wb.add_sheet(名称)
        return ExcelSheet(sheetw=sh)

    def 取sheet从名称(self, 名称: str) -> ExcelSheet:
        """按表名定位工作表。

        Args:
            名称: 已有工作表的完整表名，xlwt 查找时忽略大小写。

        Returns:
            仅用于写入的工作表。
        """
        sh = self.wb.get_sheet(名称)
        return ExcelSheet(sheetw=sh)

    def 取sheet从索引(self, 索引: int) -> ExcelSheet:
        """按从 0 开始的索引取可写工作表。

        Args:
            索引: 工作表的位置，0 对应第一张表。

        Returns:
            仅用于写入的工作表。

        Raises:
            IndexError: 工作表索引超出范围。
        """
        sh = self.wb.get_sheet(索引)
        return ExcelSheet(sheetw=sh)

    def 保存(self, 文件路径: str) -> None:
        """写出 XLS 文件，保存成功后才替换同名文件。

        Args:
            文件路径: 要写入的 .xls 文件路径。要保留原文件，请指定另一个名称，保存前至少添加一张表。
        """
        if hasattr(文件路径, "write"):
            self.wb.save(文件路径)
            return
        with _安全覆盖(文件路径) as 暂存:
            self.wb.save(str(暂存))


class Excel字体(xlwt.Font):
    """设置 XLS 字体及样式。"""

    @property
    def 轮廓(self) -> bool:
        """是否显示轮廓。"""
        return self.outline

    @轮廓.setter
    def 轮廓(self, value: bool) -> None:
        """设置轮廓。

        Args:
            value: 是否设置文字轮廓标记。
        """
        self.outline = value

    @property
    def 阴影(self) -> bool:
        """是否显示阴影。"""
        return self.shadow

    @阴影.setter
    def 阴影(self, value: bool) -> None:
        """设置阴影。

        Args:
            value: 是否设置文字阴影标记。
        """
        self.shadow = value

    @property
    def 字体名称(self) -> str:
        """返回字体名称。"""
        return self.name

    @字体名称.setter
    def 字体名称(self, value: str) -> None:
        """设置字体名称。

        Args:
            value: 显示文本的字体名称，如宋体。
        """
        self.name = value

    @property
    def 颜色(self) -> int:
        """返回调色板索引。"""
        return self.colour_index

    @颜色.setter
    def 颜色(self, value: int) -> None:
        """设置颜色。

        Args:
            value: XLS 调色板的颜色索引，0 为黑色。
        """
        self.colour_index = value

    @property
    def 大小(self) -> int:
        """返回字号的二十分之一磅计数。"""
        return self.height

    @大小.setter
    def 大小(self, value: int) -> None:
        """设置字号，单位为磅。

        Args:
            value: 字号，单位为磅。写入 12 后读回 240，读取单位为 1/20 磅。
        """
        self.height = 20 * value

    @property
    def 下划线(self) -> int:
        """返回下划线样式。"""
        return self.underline

    @下划线.setter
    def 下划线(self, value: int) -> None:
        """设置下划线。

        Args:
            value: 下划线样式，0 表示无下划线，1 表示单下划线。
        """
        self.underline = value

    @property
    def 斜体(self) -> bool:
        """是否使用斜体。"""
        return self.italic

    @斜体.setter
    def 斜体(self, value: bool) -> None:
        """设置斜体。

        Args:
            value: 是否倾斜文字。
        """
        self.italic = value

    @property
    def 粗体(self) -> bool:
        """是否使用粗体。"""
        return self.bold

    @粗体.setter
    def 粗体(self, value: bool) -> None:
        """设置粗体。

        Args:
            value: 是否加粗文字。
        """
        self.bold = value

    @property
    def 删除线(self) -> bool:
        """是否显示删除线。"""
        return self.struck_out

    @删除线.setter
    def 删除线(self, value: bool) -> None:
        """设置删除线。

        Args:
            value: 是否在文字中间加删除线。
        """
        self.struck_out = value


class Excel对齐方式(xlwt.Alignment):
    """提供 BIFF 水平和垂直对齐常量。"""

    水平_常规 = 0
    水平_左对齐 = 1
    水平_居中对齐 = 2
    水平_右对齐 = 3
    水平_填满 = 4
    水平_两端对齐 = 5
    水平_中心选择 = 6
    水平_分散 = 7
    垂直_顶端对齐 = 0
    垂直_居中对齐 = 1
    垂直_底端对齐 = 2
    垂直_两端对齐 = 3
    垂直_分散 = 4

    @property
    def 水平方向(self) -> int:
        """水平对齐常量。"""
        return self.horz

    @水平方向.setter
    def 水平方向(self, value: int) -> None:
        """设置水平方向。

        Args:
            value: 水平对齐常量，如 Excel对齐方式.水平_左对齐。
        """
        self.horz = value

    @property
    def 垂直方向(self) -> int:
        """垂直对齐常量。"""
        return self.vert

    @垂直方向.setter
    def 垂直方向(self, value: int) -> None:
        """设置垂直方向。

        Args:
            value: 垂直对齐常量，如 Excel对齐方式.垂直_顶端对齐。
        """
        self.vert = value

    @property
    def 自动换行(self) -> int:
        """返回换行标识，1 为启用。"""
        return self.wrap

    @自动换行.setter
    def 自动换行(self, value: int) -> None:
        """设置自动换行。

        Args:
            value: 设为 1 启用单元格内换行，0 关闭。
        """
        if value:
            self.wrap = 1
        else:
            self.wrap = 0


class Excel样式(xlwt.XFStyle):
    """封装工作表单元格格式。"""

    @property
    def 字体(self) -> xlwt.Font:
        """获取字体对象。"""
        return self.font

    @字体.setter
    def 字体(self, value: xlwt.Font) -> None:
        """设置字体。

        Args:
            value: 字体和字号设置，可用 创建Excel字体() 构造。
        """
        self.font = value

    @property
    def 对齐方式(self) -> xlwt.Alignment:
        """获取对齐设置。"""
        return self.alignment

    @对齐方式.setter
    def 对齐方式(self, value: xlwt.Alignment) -> None:
        """设置对齐方式。

        Args:
            value: 水平和垂直对齐设置，可用 创建Excel对齐方式() 构造。
        """
        self.alignment = value

    @property
    def 边框(self) -> xlwt.Borders:
        """获取边框样式。"""
        return self.borders

    @边框.setter
    def 边框(self, value: xlwt.Borders) -> None:
        """设置边框。

        Args:
            value: 四边的线型与颜色，可用 创建Excel边框() 构造。
        """
        self.borders = value

    @property
    def 背景颜色(self) -> xlwt.Pattern:
        """获取填充样式。"""
        return self.pattern

    @背景颜色.setter
    def 背景颜色(self, value: xlwt.Pattern) -> None:
        """设置背景颜色。

        Args:
            value: 单元格填充样式，可用 创建Excel背景颜色() 构造。
        """
        self.pattern = value


def 打开Excel(文件路径: str, 编辑: bool = False, 保留样式: bool = False) -> Excel:
    """读取 XLS 工作簿，编辑和保留格式均默认关闭。

    Args:
        文件路径: 要读取的 .xls 文件路径。
        编辑: 设为 True 时创建可写副本。读取仍取自原始工作簿，查看改动需保存后重新打开。
        保留样式: 设为 True 时读取原有格式信息，便于复制工作簿时保留样式。

    Returns:
        已打开的 XLS 工作簿，可按名称或索引获取工作表。

    Raises:
        FileNotFoundError: 没有找到指定文件。
    """
    excel = Excel()
    excel.打开Excel(文件路径, 编辑=编辑, 保留样式=保留样式)
    return excel


def 创建Excel空工作簿() -> Excel写工作簿:
    """创建可写的 XLS 工作簿。先调用 `添加sheet()` 创建工作表，A1 对应 (0, 0)。"""
    excel = Excel写工作簿()
    return excel


def 创建Excel字体(
    字体名称: str = "宋体",
    轮廓: bool = False,
    阴影: bool = False,
    颜色: int = 0,
    大小: int = 12,
    下划线: bool = False,
    斜体: bool = False,
    粗体: bool = False,
    删除线: bool = False,
) -> Excel字体:
    """创建字体，大小以磅为单位，颜色为调色板索引。

    Args:
        字体名称: 显示文本的字体名称，如宋体。
        轮廓: 是否设置文字轮廓标记。
        阴影: 是否设置文字阴影标记。
        颜色: XLS 调色板的颜色索引，0 为黑色。
        大小: 字号，单位为磅。写入 12 后读回 240，读取单位为 1/20 磅。
        下划线: 是否添加单下划线。
        斜体: 是否倾斜文字。
        粗体: 是否加粗文字。
        删除线: 是否在文字中间加删除线。

    Returns:
        可传给 创建Excel样式() 的字体对象。
    """
    字体 = Excel字体()
    字体.轮廓 = 轮廓
    字体.阴影 = 阴影
    字体.字体名称 = 字体名称
    字体.颜色 = 颜色
    字体.大小 = 大小
    字体.下划线 = 下划线
    字体.斜体 = 斜体
    字体.粗体 = 粗体
    字体.删除线 = 删除线
    return 字体


def 创建Excel对齐方式(
    水平方向: int = Excel对齐方式.水平_居中对齐,
    垂直方向: int = Excel对齐方式.垂直_居中对齐,
    自动换行: bool = False,
) -> Excel对齐方式:
    """创建对齐设置，默认水平和垂直居中。

    Args:
        水平方向: 水平对齐常量，如 Excel对齐方式.水平_左对齐。
        垂直方向: 垂直对齐常量，如 Excel对齐方式.垂直_顶端对齐。
        自动换行: 文字较长时是否在单元格内换行。
    """
    对齐方式 = Excel对齐方式()
    对齐方式.水平方向 = 水平方向
    对齐方式.垂直方向 = 垂直方向
    对齐方式.自动换行 = 自动换行
    return 对齐方式


def 创建Excel边框(
    左边边框: int = 0,
    右边边框: int = 0,
    顶边边框: int = 0,
    底边边框: int = 0,
    左边颜色: int = 64,
    右边颜色: int = 64,
    顶边颜色: int = 64,
    底边颜色: int = 64,
) -> xlwt.Borders:
    """为四条边分别设置线型和颜色索引。

    Args:
        左边边框: 左边线型，0 为无边框，1 为细线。
        右边边框: 右边线型，0 为无边框，1 为细线。
        顶边边框: 顶边线型，0 为无边框，1 为细线。
        底边边框: 底边线型，0 为无边框，1 为细线。
        左边颜色: 左边的调色板颜色索引，64 为自动颜色。
        右边颜色: 右边的调色板颜色索引，64 为自动颜色。
        顶边颜色: 顶边的调色板颜色索引，64 为自动颜色。
        底边颜色: 底边的调色板颜色索引，64 为自动颜色。
    """
    borders = xlwt.Borders()
    borders.left = 左边边框
    borders.right = 右边边框
    borders.top = 顶边边框
    borders.bottom = 底边边框
    borders.left_colour = 左边颜色
    borders.right_colour = 右边颜色
    borders.top_colour = 顶边颜色
    borders.bottom_colour = 底边颜色
    return borders


def 创建Excel背景颜色(颜色索引: int | None = None) -> xlwt.Pattern:
    """使用调色板索引填充，None 表示不填充。

    Args:
        颜色索引: 填充色在 XLS 调色板中的索引。传入数字时使用纯色填充。
    """
    pattern = xlwt.Pattern()
    if 颜色索引 is not None:
        pattern.pattern = xlwt.Pattern.SOLID_PATTERN
        pattern.pattern_fore_colour = 颜色索引
    return pattern


def 创建Excel保护(单元格锁定: int = 1, 公式隐藏: int = 0) -> xlwt.Protection:
    """配置单元格锁定与公式隐藏标记。

    Args:
        单元格锁定: 工作表启用保护后，1 锁定单元格，0 允许修改。
        公式隐藏: 工作表启用保护后，1 隐藏公式，0 显示公式。
    """
    protection = xlwt.Protection()
    protection.cell_locked = 单元格锁定
    protection.formula_hidden = 公式隐藏
    return protection


def 创建Excel样式(
    字体: Excel字体 | None = None,
    对齐方式: Excel对齐方式 | None = None,
    边框: xlwt.Borders | None = None,
    背景颜色: xlwt.Pattern | None = None,
    保护: xlwt.Protection | None = None,
) -> Excel样式:
    """组合各项格式，省略的部分按次创建独立默认值。

    Args:
        字体: 字体和字号设置，可用 创建Excel字体() 构造。
        对齐方式: 水平和垂直对齐设置，可用 创建Excel对齐方式() 构造。
        边框: 四边的线型与颜色，可用 创建Excel边框() 构造。
        背景颜色: 单元格填充样式，可用 创建Excel背景颜色() 构造。
        保护: 单元格锁定和公式隐藏设置，可用 创建Excel保护() 构造。

    Returns:
        可直接传给 ExcelSheet.置内容 的样式对象。
    """
    样式 = Excel样式()
    样式.字体 = 字体 if 字体 is not None else 创建Excel字体()
    样式.对齐方式 = 对齐方式 if 对齐方式 is not None else 创建Excel对齐方式()
    样式.边框 = 边框 if 边框 is not None else 创建Excel边框()
    样式.背景颜色 = 背景颜色 if 背景颜色 is not None else 创建Excel背景颜色()
    样式.protection = 保护 if 保护 is not None else 创建Excel保护()
    return 样式
