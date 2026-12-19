"""Excel 表格读写。默认使用 openpyxl，旧版 XLS 接口位于 excel_xlwr。"""

from .excel_openpyxl import Excel as Excel

__all__ = ["Excel"]
