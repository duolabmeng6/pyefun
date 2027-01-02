"""验证 XLSX 整行整列读取时的数据、空位与只读扫描次数。"""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st


@given(
    单元格=st.dictionaries(
        st.tuples(st.integers(1, 6), st.integers(1, 6)),
        st.sampled_from([None, 0, False, 3.5, "中文", "=1+2"]),
        max_size=12,
    )
)
@example(单元格={})
@example(单元格={(2, 1): "茶", (4, 6): 7, (6, 2): None})
@settings(max_examples=20, deadline=None)
def test_整行整列读取与逐格读取一致(单元格):
    pytest.importorskip("openpyxl")
    from pyefun.excel.excel_openpyxl2 import 表格

    数据 = BytesIO()
    表 = 表格()
    表.创建空白工作簿()
    for (行, 列), 值 in 单元格.items():
        表.置内容(行, 列, 值)
    表.保存(数据)
    表.关闭()

    for 只读 in (True, False):
        表.读取_工作簿对象(数据, 只读=只读)
        try:
            行数, 列数 = 表.取行数(), 表.取列数()
            for 行 in range(1, 行数 + 1):
                assert 表.取某行的所有内容(行) == [表.取内容(行, i) for i in range(1, 列数 + 1)]
            for 列 in range(1, 列数 + 1):
                assert 表.取某列的所有内容(列) == [表.取内容(i, 列) for i in range(1, 行数 + 1)]
            assert 表.取某行的所有内容(行数 + 1) == [None] * 列数
            for 读取 in (表.取某行的所有内容, 表.取某列的所有内容):
                with pytest.raises(ValueError):
                    读取(0)
                with pytest.raises(TypeError):
                    读取(None)
        finally:
            表.关闭()


def test_只读模式每次至多打开一次工作表():
    pytest.importorskip("openpyxl")
    from pyefun.excel.excel_openpyxl2 import 表格

    数据 = BytesIO()
    表 = 表格()
    表.创建空白工作簿()
    表.置内容(32, 8, "末尾")
    表.保存(数据)
    表.关闭()
    表.读取_工作簿对象(数据, 只读=True)
    try:
        with patch.object(ZipFile, "open", autospec=True, side_effect=ZipFile.open) as 打开:
            assert 表.取某列的所有内容(8) == [None] * 31 + ["末尾"]
            assert 打开.call_count <= 1
            打开.reset_mock()
            assert 表.取某行的所有内容(32) == [None] * 7 + ["末尾"]
            assert 打开.call_count <= 1
    finally:
        表.关闭()


def test_无尺寸清单首次读取行列或按货号查整行只解压一次(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    from pyefun.excel.excel_openpyxl2 import 表格

    路径 = tmp_path / "库存清单.xlsx"
    订单 = openpyxl.Workbook(write_only=True)
    for 名称 in ("按列", "按行", "空行", "缺列", "查首条", "缺货", "查零值"):
        页 = 订单.create_sheet(名称)
        for 行 in ([], ["商品", "库存"], [], ["青梅", 0], ["青梅", "=2+3", False], [], []):
            页.append(行)
    订单.save(路径)

    表 = 表格()
    表.读取_工作簿对象(路径, 只读=True)
    try:
        for 名称, 读取, 序号, 预期 in (
            ("按列", 表.获取_某列的所有值, 2, [None, "库存", None, 0, "=2+3"]),
            ("按行", 表.获取_某行所有值, 2, ["商品", "库存", None]),
            ("空行", 表.取某行的所有内容, 3, [None] * 3),
            ("缺列", 表.取某列的所有内容, 7, [None] * 5),
            ("查首条", lambda 列: 表.获取_关键字_行内容("青梅", 列), 1, ["青梅", 0, None]),
            ("缺货", lambda 列: 表.获取_关键字_行内容("茶", 列), 1, "没有查询数据"),
            ("查零值", lambda 列: 表.获取_关键字_行内容(0, 列), 2, ["青梅", 0, None]),
        ):
            表.选择表(名称)
            with patch.object(ZipFile, "open", autospec=True, side_effect=ZipFile.open) as 打开:
                assert 读取(序号) == 预期
                assert (表.取行数(), 表.取列数()) == (5, 3)
                assert 打开.call_count == 1
    finally:
        表.退出()

    class 预览表(表格):
        def 取行数(self):
            return 2

    预览 = 预览表()
    预览.读取_工作簿对象(路径, 只读=True)
    try:
        assert 预览.取某列的所有内容(2) == [None, "库存"]
    finally:
        预览.退出()


def test_自定义工作表只需提供原有的逐格接口():
    pytest.importorskip("openpyxl")
    from pyefun.excel import Excel

    对象 = Excel()
    对象.st = SimpleNamespace(
        max_row=2, max_column=3, cell=lambda row, column: SimpleNamespace(value=(row, column))
    )
    assert 对象.取某行的所有内容(2) == [(2, 1), (2, 2), (2, 3)]
    assert 对象.取某列的所有内容(3) == [(1, 3), (2, 3)]


def test_流式订单查序号或按表头读取时不预读整表(tmp_path, monkeypatch):
    openpyxl = pytest.importorskip("openpyxl")
    from pyefun.excel.excel_openpyxl2 import 表格

    路径 = tmp_path / "收货清单.xlsx"
    簿 = openpyxl.Workbook(write_only=True)
    清单 = 簿.create_sheet()
    for 行 in ([], ["货号", None, "数量", "数量"], [], ["甲", None, 0], ["甲", 3], [None, "乙"]):
        清单.append(行)
    簿.save(路径)
    表 = 表格()
    表.读取_工作簿对象(路径, 只读=True)
    迭代 = 表.st.iter_rows
    扫描 = []

    def 记录扫描(**参数):
        数量 = 0
        try:
            for 行 in 迭代(**参数):
                数量 += 1
                yield 行
        finally:
            扫描.append(数量)

    monkeypatch.setattr(表.st, "iter_rows", 记录扫描)
    try:
        assert 表.获取_关键字_行内容("甲", 1, 只取id=True) == 4
        assert 表.获取_关键字_列内容("数量", 2, 只取id=True) == 3
        assert 扫描 == [4, 1]
        assert 表.获取_关键字_列内容("缺货", 2) == "没有查询数据"
        assert 扫描[-1] == 1
        assert 表.获取_关键字_列内容("数量", 2) == [None, "数量", None, 0, None, None]
        assert 扫描 == [4, 1, 1, 1, 6]
        assert 表.获取_关键字_行内容(0, 3, True) == 4
        assert 表.获取_关键字_列内容("乙", 6, True) == 2
        assert 表.获取_关键字_行内容("甲", 8, True) == "没有查询数据"
        assert 表.获取_关键字_列内容("甲", 8, True) == "没有查询数据"
        assert 表.获取_关键字_列内容(None, 5, True) == 3
        assert 表.获取_关键字_行内容("甲", 1) == ["甲", None, 0, None]
        assert (表.取行数(), 表.取列数()) == (6, 4)
    finally:
        表.退出()


def test_只读打开流式导出的订单表(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    from pyefun.excel.excel_openpyxl2 import 表格

    路径 = tmp_path / "导出 12 月订单.xlsx"
    簿 = openpyxl.Workbook(write_only=True)
    订单 = 簿.create_sheet("明细")
    for 行 in (["商品", "数量"], ["梨", 3], [], ["橙", 9, "赠品"], []):
        订单.append(行)
    簿.create_sheet("空白")
    簿.create_sheet("小计").append(["合计", "=3+9"])
    簿.save(路径)

    表 = 表格()
    表.读取_工作簿对象(路径, 只读=True)
    try:
        with patch.object(ZipFile, "open", autospec=True, side_effect=ZipFile.open) as 打开:
            assert (表.取行数(), 表.取列数()) == (4, 3)
            assert 打开.call_count == 1
        assert 表.取某列的所有内容(2) == ["数量", 3, None, 9]
        assert 表.获取_关键字_行内容("梨", 1) == ["梨", 3, None]
        assert 表.获取_关键字_列内容("数量", 1, 只取id=True) == 2
        表.选择表("空白")
        assert 表.取某行的所有内容(1) == 表.取某列的所有内容(1) == [None]
        assert (表.取行数(), 表.取列数()) == (1, 1)
        表.选择表("小计")
        assert 表.取某行的所有内容(1) == ["合计", "=3+9"]
        assert (表.取行数(), 表.取列数()) == (1, 2)
        表.选择表("明细")
        assert 表.取某行的所有内容(3) == [None] * 3
    finally:
        表.退出()


def test_只读查找首条订单后立即结束扫描(monkeypatch):
    pytest.importorskip("openpyxl")
    from pyefun.excel.excel_openpyxl2 import 表格

    文件 = BytesIO()
    表 = 表格()
    表.创建空白工作簿()
    for 行号 in (2, 3, 300):
        表.置内容(行号, 2, "茶")
        表.置内容(行号, 3, 行号)
    表.保存(文件)
    表.关闭()
    表.读取_工作簿对象(文件, 只读=True)
    迭代 = 表.st.iter_rows
    扫描 = []

    def 记录扫描(**参数):
        读过 = []
        扫描.append(读过)
        for 行 in 迭代(**参数):
            读过.append(行)
            yield 行

    monkeypatch.setattr(表.st, "iter_rows", 记录扫描)
    try:
        assert 表.获取_关键字_行内容("茶", 2) == [None, "茶", 2]
        assert 表.获取_关键字_行内容("茶", 2, 只取id=True) == 2
        assert [len(行) for 行 in 扫描] == [2, 2]
        assert 表.获取_关键字_行内容(None, 1) == [None] * 3
        assert 表.获取_关键字_行内容(None, 5) == [None] * 3
        assert 表.获取_关键字_行内容(300, 3) == [None, "茶", 300]
        assert 表.获取_关键字_行内容("300", 3) == "没有查询数据"
        with pytest.raises(ValueError):
            表.获取_关键字_行内容("茶", 0)
    finally:
        表.退出()
