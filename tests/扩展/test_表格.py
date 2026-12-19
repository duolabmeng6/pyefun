"""用临时工作簿验证两种 Excel 文件格式及兼容入口。"""

import pytest


def test_xlsx(tmp_path):
    pytest.importorskip("openpyxl")
    from pyefun.excel import Excel
    from pyefun.excel.excel_openpyxl2 import 表格

    p = tmp_path / "课程.xlsx"
    book = Excel()
    book.创建空白工作簿()
    book.置当前sheet名称("学生")
    book.创建Sheet("成绩")
    assert book.取所有sheet名称() == ["学生", "成绩"]
    book.置当前sheet("学生")
    book.置内容(行=1, 列=1, 内容="张三")
    book.置内容(2, 2, 77)
    book.置单元格对齐方式(1, 1)
    book.置单元格字体风格(1, 1, 加粗=True)
    book.置单元格边框(1, 1)
    book.置单元格背景颜色(1, 1, "ff0000")
    book.置列宽("A", 10)
    book.置行高(1, 20)
    book.合并单元格("C1:C2")
    assert book.取某列的所有内容(1) == ["张三", None]
    assert book.取某行的所有内容(2) == [None, 77, None]
    assert book.取行数() == 2 and book.取列数() == 3
    book.保存(p)
    book.关闭()
    book.打开Excel(p)
    assert book.取当前sheet名称() == "学生"
    assert book.取内容(1, 1) == "张三"
    assert book.取当前sheet对象()["A1"].font.bold
    book.删除当前sheet()
    assert book.取当前sheet名称() == "成绩"
    with pytest.raises(ValueError):
        book.删除当前sheet()
    book.关闭()
    legacy = 表格()
    legacy.读取_工作簿对象(p)
    assert legacy.获取_关键字_列内容(关键字=77, 关键列=2) == [None, 77]
    assert legacy.获取_关键字_行内容("张三", 1, 只取id=True) == 1
    assert legacy.获取_关键字_行内容("李四", 1) == "没有查询数据"
    legacy.填充_单元格颜色(行=1, 列=1, 颜色="红")
    assert legacy.获取_单元格内容(行=2, 列=2) == 77
    legacy.退出()


def test_xls(tmp_path):
    for package in ["openpyxl", "xlwt", "xlrd", "xlutils"]:
        pytest.importorskip(package)
    from pyefun.excel import excel_xlwr as xls

    a, b = xls.创建Excel空工作簿(), xls.创建Excel空工作簿()
    path = str(tmp_path / "表.xls")
    assert a.wb is not b.wb
    s = a.添加sheet("数据")
    fmt = xls.创建Excel样式()
    assert fmt.字体 is not xls.创建Excel样式().字体
    s.置内容(0, 0, "物品", fmt)
    s.置内容(1, 0, "铅笔")
    s.置列宽(0, 10)
    s.置行高(1, 15)
    a.保存(path)
    reader = xls.打开Excel(path, 编辑=True)
    assert reader.取sheet名称() == ["数据"]
    assert reader.取sheet数量() == 1
    assert reader.取sheet从索引(0).取内容(0, 0) == "物品"
    sheet = reader.取sheet从名称("数据")
    assert sheet.取行数() == 2 and sheet.取列数() == 1
    assert sheet.取列所有内容(0) == ["物品", "铅笔"]
    assert sheet.取行所有内容(1) == ["铅笔"]
    sheet.置内容(1, 0, "钢笔")
    reader.保存(path)
    assert xls.打开Excel(path).取sheet从名称("数据").取内容(1, 0) == "钢笔"


def test_旧表格入口与插图(tmp_path, capsys):
    pytest.importorskip("openpyxl")
    image = pytest.importorskip("PIL.Image")
    from pyefun.excel.excel_openpyxl2 import 表格

    p = tmp_path / "图.png"
    image.new("RGB", (3, 3)).save(p)
    book = 表格()
    book.创建_工作簿对象()
    book.重命名_当前工作表("旧表")
    book.创建_工作表("新表")
    assert book.查看_所有工作表名字() == ["旧表", "新表"]
    book.选择表("旧表")
    assert book.获取_当前工作表_名称() == "旧表"
    book.删除_当前工作表("新表")
    book.写入_单元格内容(2, 3, "文字")
    assert book.获取_工作表行数() == 2 and book.获取_工作表列数() == 3
    assert book.获取_关键字_行内容("文字", 3) == [None, None, "文字"]
    assert book.获取_关键字_列内容("不存在", 2) == "没有查询数据"
    book.获取_当前表格所有内容()
    assert "文字" in capsys.readouterr().out
    book.置图片(图片路径=p)
    book.保存_工作簿(tmp_path / "图文.xlsx")
    book.退出()
    from zipfile import ZipFile

    with ZipFile(tmp_path / "图文.xlsx") as contents:
        assert "xl/media/image1.png" in contents.namelist()


def test_XLS字体与样式():
    for package in ["openpyxl", "xlwt", "xlrd", "xlutils"]:
        pytest.importorskip(package)
    from pyefun.excel import excel_xlwr as xls

    font = xls.创建Excel字体(字体名称="字体", 大小=8, 下划线=True, 颜色=2, 删除线=True)
    assert font.字体名称 == "字体" and font.大小 == 160
    assert font.下划线 and font.删除线 and font.颜色 == 2
    assert not (font.轮廓 or font.阴影 or font.粗体 or font.斜体)
    align = xls.创建Excel对齐方式(自动换行=True)
    assert align.自动换行 and align.水平方向 == 2 and align.垂直方向 == 1
    style = xls.创建Excel样式(字体=font, 对齐方式=align, 背景颜色=xls.创建Excel背景颜色(3))
    assert style.字体 is font and style.对齐方式 is align
    assert style.背景颜色.pattern_fore_colour == 3
    assert style.边框.left == 0
