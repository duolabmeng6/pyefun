"""兼容旧版表格接口，行列从 1 开始，工作表位置从 0 开始。"""

from os import PathLike
from typing import Any

from openpyxl import load_workbook

from .excel_openpyxl import Excel


class 表格(Excel):
    """在 Excel 上保留旧式工作表名称与按关键字查找方法。"""

    def 创建_工作簿对象(self) -> None:
        """创建空工作簿并选择默认表。"""
        self.创建空白工作簿()

    def 查看_所有工作表名字(self) -> list[str]:
        """按原顺序取全部表名。"""
        return self.取所有sheet名称()

    def 获取_当前工作表_名称(self) -> str:
        """返回当前表名。"""
        return self.取当前sheet名称()

    def 获取_工作表行数(self) -> int:
        """读取已使用的最大行号。"""
        return self.取行数()

    def 获取_工作表列数(self) -> int:
        """读取已使用的最大列号。"""
        return self.取列数()

    def 获取_单元格内容(self, 行: int, 列: int) -> Any:
        """从 1 开始按行列读取单元格内容。"""
        return self.取内容(行, 列)

    def 退出(self) -> None:
        """关闭工作簿，修改需提前保存。"""
        self.关闭()

    def 创建_工作表(self, 工作表名称: str, 位置: int | None = None) -> None:
        """在指定索引插入工作表并选中，默认追加到末尾。"""
        self.st = self.wb.create_sheet(工作表名称, 位置)

    def 读取_工作簿对象(self, path: str | PathLike[str], 只读: bool = False) -> None:
        """载入工作簿并选中第一张表。只读模式下不支持修改。"""
        self.wb = load_workbook(path, read_only=只读)
        self.设置_默认工作表对象()

    def 设置_默认工作表对象(self) -> None:
        """切换到第一张工作表。"""
        self.st = self.wb.worksheets[0]

    def 选择表(self, 表名: str) -> None:
        """切换到指定名称的工作表。"""
        self.置当前sheet(表名)

    def 获取_关键字_行内容(
        self, 关键字: Any, 关键列: int, 只取id: bool = False
    ) -> int | list[Any] | str:
        """在指定列查找首个相等值，返回整行、行号或“没有查询数据”。"""
        for i, value in enumerate(self.取某列的所有内容(关键列), 1):
            if value == 关键字:
                return i if 只取id else self.获取_某行所有值(i)
        return "没有查询数据"

    def 获取_关键字_列内容(
        self, 关键字: Any, 关键列: int, 只取id: bool = False
    ) -> int | list[Any] | str:
        """历史参数“关键列”指行号，返回首个匹配列、列号或“没有查询数据”。"""
        for i, value in enumerate(self.取某行的所有内容(关键列), 1):
            if value == 关键字:
                return i if 只取id else self.获取_某列的所有值(i)
        return "没有查询数据"

    def 获取_某列的所有值(self, 列: int) -> list[Any]:
        """按行读取一列。"""
        return self.取某列的所有内容(列)

    def 获取_某行所有值(self, 行: int) -> list[Any]:
        """按列读取一行。"""
        return self.取某行的所有内容(行)

    def 重命名_当前工作表(self, 新表名: str) -> None:
        """修改当前表名。"""
        self.置当前sheet名称(新表名)

    def 写入_单元格内容(self, 行: int, 列: int, 值: Any) -> None:
        """按行列写入值。"""
        self.置内容(行, 列, 值)

    def 获取_当前表格所有内容(self) -> None:
        """逐行打印当前工作表。"""
        for row in self.st.values:
            print(*row)

    def 填充_单元格颜色(self, 行: int, 列: int, 颜色: str) -> None:
        """接受白、黑、红、黄、绿、蓝，其他名称按白色处理。"""
        colors = {
            "白": "ffffff",
            "黑": "000000",
            "红": "ff0000",
            "黄": "ffff00",
            "绿": "33ff00",
            "蓝": "0000ff",
        }
        self.置单元格背景颜色(行, 列, colors.get(颜色, "ffffff"))

    def 保存_工作簿(self, 文件名: str | PathLike[str]) -> None:
        """保存工作簿，覆盖同名文件。"""
        self.保存(文件名)

    def 删除_当前工作表(self, 工作表名: str | None = None) -> None:
        """删除指定或当前工作表，至少保留一张表。"""
        self.删除当前sheet(工作表名)
