"""以独立工作簿、内存数据库和替身游标验证读写结果。"""

import sqlite3
from contextlib import closing
from io import BytesIO
from unittest.mock import Mock

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun.数据库.sqlite工具类 import sqlite工具类


@given(顺序=st.integers(1, 6).flatmap(lambda n: st.permutations(range(n))))
@example(顺序=[2, 0, 1])
@settings(deadline=None)
def test_XLSX按任意顺序删除工作表总有可读的当前表(顺序):
    pytest.importorskip("openpyxl")
    from pyefun.excel import Excel

    簿 = Excel()
    簿.创建空白工作簿()
    保留 = [f"页{i}" for i in range(len(顺序))]
    簿.置当前sheet名称(保留[0])
    簿.置内容(1, 1, 保留[0])
    for 页 in 保留[1:]:
        簿.创建Sheet(页)
        簿.置内容(1, 1, 页)
    for i in 顺序:
        页 = f"页{i}"
        之前 = 簿.取当前sheet名称()
        if len(保留) == 1:
            with pytest.raises(ValueError):
                簿.删除当前sheet()
        else:
            簿.删除当前sheet(None if 页 == 之前 else 页)
            保留.remove(页)
        assert 簿.取所有sheet名称() == 保留
        当前 = 簿.取当前sheet名称()
        assert 当前 in 保留 and 簿.取内容(1, 1) == 当前
        if 之前 in 保留:
            assert 当前 == 之前
    簿.关闭()


@given(颜色=st.integers(1, 63), 行=st.integers(0, 15), 列=st.integers(0, 15))
def test_XLS同名表的数据与默认字体互相独立(颜色, 行, 列):
    xlrd = pytest.importorskip("xlrd")
    for 包名 in ("openpyxl", "xlwt", "xlutils"):
        pytest.importorskip(包名)
    from pyefun.excel import excel_xlwr as xls

    甲, 乙 = xls.创建Excel空工作簿(), xls.创建Excel空工作簿()
    彩色, 默认 = xls.创建Excel样式(), xls.创建Excel样式()
    彩色.字体.颜色 = 颜色
    甲.添加sheet("成绩").置内容(行, 列, "甲", 彩色)
    乙.添加sheet("成绩").置内容(行, 列, "乙", 默认)

    for 簿, 内容, 色号 in [(甲, "甲", 颜色), (乙, "乙", 0)]:
        缓冲 = BytesIO()
        簿.保存(缓冲)
        with xlrd.open_workbook(file_contents=缓冲.getvalue(), formatting_info=True) as 读:
            单元格 = 读.sheet_by_name("成绩").cell(行, 列)
            assert 单元格.value == 内容
            字体 = 读.xf_list[单元格.xf_index].font_index
            assert 读.font_list[字体].colour_index == 色号


@given(值=st.lists(st.one_of(st.text(max_size=16), st.none()), min_size=1, max_size=10))
@example(值=["", "林'雪", None, "林'雪"])
def test_SQLite提交前读完RETURNING的所有行(值):
    with sqlite工具类(":memory:") as 库:
        库.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT)")
        占位符 = ", ".join(["(?)"] * len(值))
        返回 = 库.execute(f"INSERT INTO t(name) VALUES {占位符} RETURNING id, name", 值)
        期望 = list(enumerate(值, start=1))
        # SQLite 不保证 RETURNING 的行序。
        assert sorted((行["id"], 行["name"]) for 行 in 返回) == 期望
        assert 库.execute("SELECT * FROM t ORDER BY id", result_dict=False) == 期望
    with pytest.raises(sqlite3.ProgrammingError):
        库.execute("SELECT 1")


@given(
    值=st.lists(st.text(max_size=12), min_size=2, max_size=8),
    文本=st.text(max_size=16),
    位置=st.integers(-1, 1),
    条件=st.sampled_from(["", "id=1", "id % 2 = 0"]),
)
@example(值=["甲", "乙"], 文本="O'Neil 80%", 位置=1, 条件="id % 2 = 0")
@example(值=["甲", "乙"], 文本="前缀", 位置=0, 条件="")
def test_MySQL追加仅改变匹配行并保持文本原样(值, 文本, 位置, 条件):
    """模拟驱动处理占位符，再用 SQLite 执行这条可移植的更新语句。"""
    pytest.importorskip("pymysql")
    from pyefun.数据库.mysql数据库 import 游标类

    驱动 = Mock()
    游标类(驱动).追加内容("t", "name", 文本, 位置, 条件)
    语句, 参数 = 驱动.execute.call_args.args
    assert 参数 == (文本,)
    语句 = 语句 % ("?",)
    assert 语句.upper().count(" WHERE ") == int(bool(条件))
    if 条件:
        assert 语句.count(条件) == 1
    with closing(sqlite3.connect(":memory:")) as 库:
        库.create_function("CONCAT", 2, lambda a, b: a + b)
        库.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT)")
        库.executemany("INSERT INTO t VALUES (?, ?)", enumerate(值))
        库.execute(语句, 参数)
        实际 = 库.execute("SELECT name FROM t ORDER BY id").fetchall()
    for i, 原值 in enumerate(值):
        匹配 = {"": True, "id=1": i == 1, "id % 2 = 0": i % 2 == 0}[条件]
        新值 = 原值 + 文本 if 位置 else 文本 + 原值
        assert 实际[i] == (新值 if 匹配 else 原值,)
