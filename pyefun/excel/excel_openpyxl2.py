"""兼容旧版表格接口，行列从 1 开始，工作表位置从 0 开始。"""

from contextlib import closing
from itertools import chain
from os import PathLike
from typing import Any

from openpyxl import load_workbook as load_workbook

from .excel_openpyxl import Excel, _可流式读取, _读取工作簿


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
        """从 1 开始按行列读取单元格内容。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。

        Returns:
            单元格内的值，空单元格返回 None。
        """
        return self.取内容(行, 列)

    def 退出(self) -> None:
        """关闭工作簿，修改需提前保存。"""
        self.关闭()

    def 创建_工作表(self, 工作表名称: str, 位置: int | None = None) -> None:
        """在指定索引插入工作表并选中，默认追加到末尾。

        Args:
            工作表名称: 新表名。与已有表名重复时，openpyxl 会自动追加数字。
            位置: 插入位置，从 0 开始。传 0 放在最前面，省略时追加到末尾。
        """
        self.st = self.wb.create_sheet(工作表名称, 位置)

    def 读取_工作簿对象(self, path: str | PathLike[str], 只读: bool = False) -> None:
        """载入工作簿并选中第一张数据表。只读模式下不支持修改。

        普通和只读模式均保留独立图表页的隐藏状态。

        Args:
            path: 已有 .xlsx 工作簿的路径。
            只读: 设为 True 时仅读取数据。读取结束后调用 `退出()` 释放文件。
        """
        self.wb = _读取工作簿(path, 只读)
        self.设置_默认工作表对象()

    def 设置_默认工作表对象(self) -> None:
        """切换到第一张工作表。"""
        self.st = self.wb.worksheets[0]

    def 选择表(self, 表名: str) -> None:
        """切换到指定名称的工作表。

        Args:
            表名: 已有工作表的完整名称，区分大小写。

        Raises:
            KeyError: 没有找到同名工作表。
        """
        self.置当前sheet(表名)

    def _可直接查找(self, 值: Any, 序号: int) -> bool:
        """普通值无需补齐末尾空位。查询空值或自定义对象仍按整表尺寸比较。"""
        return (
            type(self) is 表格 and type(值) in (str, int, float, bool) and _可流式读取(self, 序号)
        )

    def _直接查序号(self, 值: Any, 序号: int, *, 横向: bool) -> int | str:
        if 横向:
            区域 = self.st.iter_rows(min_row=序号, max_row=序号, values_only=True)
        else:
            区域 = self.st.iter_rows(min_col=序号, max_col=序号, values_only=True)
        with closing(区域):
            for 位置, 内容 in enumerate(chain.from_iterable(区域), 1):
                if 内容 == 值:
                    return 位置
        return "没有查询数据"

    def 获取_关键字_行内容(
        self, 关键字: Any, 关键列: int, 只取id: bool = False
    ) -> int | list[Any] | str:
        """在指定列从上往下查找首个相等的值，定位对应行。

        Args:
            关键字: 与单元格原值比较的内容。数值 `3` 与文本 `"3"` 不相等。
            关键列: 从上往下查找的列号，从 1 开始。
            只取id: 设为 True 时只返回行号。

        Returns:
            首个匹配行的值列表，或从 1 开始的行号。未找到时返回字符串“没有查询数据”。
        """
        if self._可直接查找(关键字, 关键列):
            if 只取id is True:
                return self._直接查序号(关键字, 关键列, 横向=False)
            if 只取id is False and self.st.max_column is None and self.st.max_row is None:
                # 后面的订单可能更宽，扫完才能补齐首条匹配的尾部空列。
                _, 列数, 命中 = self._测量范围(关键列, 关键字=关键字)
                if 命中 is not None:
                    return 命中 + [None] * (列数 - len(命中)) if 命中 else "没有查询数据"
        if type(self) is 表格 and _可流式读取(self, 关键列) and 关键列 <= self.取列数():
            # 只查行号时无需组装整行。命中后立即关闭读取流，避免再次解压定位。
            首列, 末列 = (关键列, 关键列) if 只取id is True else (1, self.取列数())
            区域 = self.st.iter_rows(min_col=首列, max_col=末列, values_only=True)
            with closing(区域):
                for i in range(1, self.取行数() + 1):
                    行 = next(区域, ())
                    if (行[关键列 - 首列] if 行 else None) == 关键字:
                        if 只取id:
                            return i
                        return list(行) if 行 else [None] * 末列
            return "没有查询数据"
        for i, value in enumerate(self.取某列的所有内容(关键列), 1):
            if value == 关键字:
                return i if 只取id else self.获取_某行所有值(i)
        return "没有查询数据"

    def 获取_关键字_列内容(
        self, 关键字: Any, 关键列: int, 只取id: bool = False
    ) -> int | list[Any] | str:
        """在指定行从左往右查找首个相等的值，定位对应列。历史参数“关键列”指行号。

        Args:
            关键字: 与单元格原值比较的内容。数值 `3` 与文本 `"3"` 不相等。
            关键列: 从左往右查找的行号，从 1 开始。这里沿用历史参数名。
            只取id: 设为 True 时只返回列号。

        Returns:
            首个匹配列的值列表，或从 1 开始的列号。未找到时返回字符串“没有查询数据”。
        """
        # 先只查表头。列名不存在时，无需为补齐表头尾部的空位扫描所有订单。
        if self._可直接查找(关键字, 关键列):
            位置 = self._直接查序号(关键字, 关键列, 横向=True)
            return 位置 if isinstance(位置, str) or 只取id else self.获取_某列的所有值(位置)
        for i, value in enumerate(self.取某行的所有内容(关键列), 1):
            if value == 关键字:
                return i if 只取id else self.获取_某列的所有值(i)
        return "没有查询数据"

    def 获取_某列的所有值(self, 列: int) -> list[Any]:
        """按行读取一列。

        Args:
            列: 列号，从 1 开始，1 对应 A 列。

        Returns:
            从上到下排列的单元格值，空位用 None 表示。
        """
        return self.取某列的所有内容(列)

    def 获取_某行所有值(self, 行: int) -> list[Any]:
        """按列读取一行。

        Args:
            行: 行号，从 1 开始。

        Returns:
            从左到右排列的单元格值，空位用 None 表示。
        """
        return self.取某行的所有内容(行)

    def 重命名_当前工作表(self, 新表名: str) -> None:
        """修改当前表名。

        Args:
            新表名: 新表名。与已有表名重复时，openpyxl 会自动追加数字。
        """
        self.置当前sheet名称(新表名)

    def 写入_单元格内容(self, 行: int, 列: int, 值: Any) -> None:
        """按行列写入值。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。
            值: 写入的值，例如文本、数值或公式。传入 None 时保留原值。
        """
        self.置内容(行, 列, 值)

    def 获取_当前表格所有内容(self) -> None:
        """逐行打印当前工作表。"""
        for row in self.st.values:
            print(*row)

    def 填充_单元格颜色(self, 行: int, 列: int, 颜色: str) -> None:
        """接受白、黑、红、黄、绿、蓝，其他名称按白色处理。

        Args:
            行: 行号，从 1 开始。
            列: 列号，从 1 开始，1 对应 A 列。
            颜色: 使用单个中文颜色名，例如红或蓝。输入十六进制色值也会按白色处理。
        """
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
        """保存工作簿，覆盖同名文件。

        Args:
            文件名: 写入 .xlsx 文件的路径。要保留原文件，请指定另一个名称。
        """
        self.保存(文件名)

    def 删除_当前工作表(self, 工作表名: str | None = None) -> None:
        """删除指定表或当前表，保留最后一张数据表和至少一个可见页。

        Args:
            工作表名: 要删除的工作表名。省略时删除当前表，删除当前表后优先切换到剩余的第一张数据表。

        Raises:
            KeyError: 工作簿中没有指定名称的表。
            ValueError: 尝试删除最后一张数据表或唯一可见页。独立图表页不能代替数据表。
        """
        self.删除当前sheet(工作表名)
