"""兼容旧版 XLS 文件。XLSX 请使用 excel_openpyxl。"""

from __future__ import annotations

from typing import Any

import xlrd
import xlwt
from xlutils.copy import copy


class Excel:
    """打开 XLS 格式工作簿，编辑模式使用可写副本。"""

    def 打开Excel(self, 文件路径: str, 编辑: bool = False, 保留样式: bool = False) -> None:
        """读取 XLS 工作簿，编辑和保留格式均默认关闭。"""
        self.工作簿读操作 = xlrd.open_workbook(
            filename=文件路径,
            verbosity=0,
            file_contents=None,
            encoding_override=None,
            formatting_info=保留样式,
            on_demand=False,
            ragged_rows=False,
        )
        self.sheetw = None
        self.编辑 = 编辑
        if self.编辑:
            self.工作簿写操作 = self.复制为写操作excel()

    def 复制为写操作excel(self) -> Excel写工作簿:
        """用当前读取的工作簿生成可写副本。"""
        wb = copy(self.工作簿读操作)
        return Excel写工作簿(wb)

    def 取sheet从索引(self, 索引: int) -> ExcelSheet:
        """索引从0开始"""
        sh = self.工作簿读操作.sheet_by_index(索引)
        if self.编辑:
            self.sheetw = self.工作簿写操作.wb.get_sheet(索引)
        return ExcelSheet(sh, sheetw=self.sheetw)

    def 取sheet从名称(self, 名称: str) -> ExcelSheet:
        """按表名定位工作表。"""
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
        """写出 XLS 文件，覆盖同名文件。"""
        self.工作簿写操作.保存(文件路径)


class ExcelSheet:
    """XLS 工作表，行、列从 0 开始。新建工作表只能写，未启用编辑时只能读。"""

    def __init__(
        self, sheet: xlrd.sheet.Sheet | None = None, sheetw: xlwt.Worksheet | None = None
    ) -> None:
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
        """按列读取指定行。"""
        return self.sheet.row_values(行)

    def 取列所有内容(self, 列: int) -> list[Any]:
        """按行读取指定列。"""
        return self.sheet.col_values(列)

    def 取内容(self, 行: int, 列: int) -> Any:
        """按行列取单元格的值。"""
        return self.sheet.cell_value(行, 列)

    def 置内容(self, 行: int, 列: int, 内容: Any, 样式: xlwt.XFStyle | None = None) -> None:
        """向可写表中写入内容和可选样式。"""
        self.sheetw.write(行, 列, 内容, 样式 if 样式 is not None else xlwt.Style.default_style)

    def 置列宽(self, 列: int, 宽度: int) -> None:
        """设置列宽，单位为默认字体的字符宽度。"""
        self.sheetw.col(列).width = 宽度 * 256

    def 置行高(self, 行: int, 高度: int) -> None:
        """设置行高，单位为磅。"""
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
        """从 BMP 文件插图，x、y 为像素偏移量。"""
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
        """从 BMP 字节串插图，支持分方向缩放。"""
        self.sheetw.insert_bitmap_data(
            row=row, col=col, data=data, x=x, y=y, scale_x=scale_x, scale_y=scale_y
        )


class Excel写工作簿:
    """封装 xlwt 工作簿。省略 wb 时创建独立实例。"""

    def __init__(self, wb: xlwt.Workbook | None = None) -> None:
        self.wb = wb if wb is not None else xlwt.Workbook()

    def 添加sheet(self, 名称: str) -> ExcelSheet:
        """按名称新增可写工作表。"""
        sh = self.wb.add_sheet(名称)
        return ExcelSheet(sheetw=sh)

    def 取sheet从名称(self, 名称: str) -> ExcelSheet:
        """按表名定位工作表。"""
        sh = self.wb.get_sheet(名称)
        return ExcelSheet(sheetw=sh)

    def 取sheet从索引(self, 索引: int) -> ExcelSheet:
        """按从 0 开始的索引取可写工作表。"""
        sh = self.wb.get_sheet(索引)
        return ExcelSheet(sheetw=sh)

    def 保存(self, 文件路径: str) -> None:
        """写出 XLS 文件，覆盖同名文件。"""
        self.wb.save(文件路径)


class Excel字体(xlwt.Font):
    """设置 XLS 字体及样式。"""

    @property
    def 轮廓(self) -> bool:
        """是否显示轮廓。"""
        return self.outline

    @轮廓.setter
    def 轮廓(self, value: bool) -> None:
        """设置轮廓。"""
        self.outline = value

    @property
    def 阴影(self) -> bool:
        """是否显示阴影。"""
        return self.shadow

    @阴影.setter
    def 阴影(self, value: bool) -> None:
        """设置阴影。"""
        self.shadow = value

    @property
    def 字体名称(self) -> str:
        """返回字体名称。"""
        return self.name

    @字体名称.setter
    def 字体名称(self, value: str) -> None:
        """设置字体名称。"""
        self.name = value

    @property
    def 颜色(self) -> int:
        """返回调色板索引。"""
        return self.colour_index

    @颜色.setter
    def 颜色(self, value: int) -> None:
        """设置颜色。"""
        self.colour_index = value

    @property
    def 大小(self) -> int:
        """返回字号的二十分之一磅计数。"""
        return self.height

    @大小.setter
    def 大小(self, value: int) -> None:
        """设置字号，单位为磅。"""
        self.height = 20 * value

    @property
    def 下划线(self) -> int:
        """返回下划线样式。"""
        return self.underline

    @下划线.setter
    def 下划线(self, value: int) -> None:
        """设置下划线。"""
        self.underline = value

    @property
    def 斜体(self) -> bool:
        """是否使用斜体。"""
        return self.italic

    @斜体.setter
    def 斜体(self, value: bool) -> None:
        """设置斜体。"""
        self.italic = value

    @property
    def 粗体(self) -> bool:
        """是否使用粗体。"""
        return self.bold

    @粗体.setter
    def 粗体(self, value: bool) -> None:
        """设置粗体。"""
        self.bold = value

    @property
    def 删除线(self) -> bool:
        """是否显示删除线。"""
        return self.struck_out

    @删除线.setter
    def 删除线(self, value: bool) -> None:
        """设置删除线。"""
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
        """设置水平方向。"""
        self.horz = value

    @property
    def 垂直方向(self) -> int:
        """垂直对齐常量。"""
        return self.vert

    @垂直方向.setter
    def 垂直方向(self, value: int) -> None:
        """设置垂直方向。"""
        self.vert = value

    @property
    def 自动换行(self) -> int:
        """返回换行标识，1 为启用。"""
        return self.wrap

    @自动换行.setter
    def 自动换行(self, value: int) -> None:
        """设置自动换行。"""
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
        """设置字体。"""
        self.font = value

    @property
    def 对齐方式(self) -> xlwt.Alignment:
        """获取对齐设置。"""
        return self.alignment

    @对齐方式.setter
    def 对齐方式(self, value: xlwt.Alignment) -> None:
        """设置对齐方式。"""
        self.alignment = value

    @property
    def 边框(self) -> xlwt.Borders:
        """获取边框样式。"""
        return self.borders

    @边框.setter
    def 边框(self, value: xlwt.Borders) -> None:
        """设置边框。"""
        self.borders = value

    @property
    def 背景颜色(self) -> xlwt.Pattern:
        """获取填充样式。"""
        return self.pattern

    @背景颜色.setter
    def 背景颜色(self, value: xlwt.Pattern) -> None:
        """设置背景颜色。"""
        self.pattern = value


def 打开Excel(文件路径: str, 编辑: bool = False, 保留样式: bool = False) -> Excel:
    """读取 XLS 工作簿，编辑和保留格式均默认关闭。"""
    excel = Excel()
    excel.打开Excel(文件路径, 编辑=编辑, 保留样式=保留样式)
    return excel


def 创建Excel空工作簿() -> Excel写工作簿:
    """创建一个空白的工作簿"""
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
    """创建字体，大小以磅为单位，颜色为调色板索引。"""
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
    """创建对齐设置，默认水平和垂直居中。"""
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
    """为四条边分别设置线型和颜色索引。"""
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
    """使用调色板索引填充，None 表示不填充。"""
    pattern = xlwt.Pattern()
    if 颜色索引 is not None:
        pattern.pattern = xlwt.Pattern.SOLID_PATTERN
        pattern.pattern_fore_colour = 颜色索引
    return pattern


def 创建Excel保护(单元格锁定: int = 1, 公式隐藏: int = 0) -> xlwt.Protection:
    """配置单元格锁定与公式隐藏标记。"""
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
    """组合各项格式，省略的部分按次创建独立默认值。"""
    样式 = Excel样式()
    样式.字体 = 字体 if 字体 is not None else 创建Excel字体()
    样式.对齐方式 = 对齐方式 if 对齐方式 is not None else 创建Excel对齐方式()
    样式.边框 = 边框 if 边框 is not None else 创建Excel边框()
    样式.背景颜色 = 背景颜色 if 背景颜色 is not None else 创建Excel背景颜色()
    样式.protection = 保护 if 保护 is not None else 创建Excel保护()
    return 样式
