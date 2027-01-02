"""回读临时工作簿，验证跨格式的工作表定位、样式和嵌入图像。"""

from functools import partial
from io import BytesIO, StringIO
from struct import pack
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest


@pytest.fixture
def xls():
    for 模块 in ("openpyxl", "xlwt", "xlrd", "xlutils"):
        pytest.importorskip(模块)
    from pyefun.excel import excel_xlwr

    return excel_xlwr


@pytest.mark.parametrize("全部隐藏", [False, True])
def test_xlsx_活动页越界时选择可见数据表并保存(tmp_path, 全部隐藏):
    表格库 = pytest.importorskip("openpyxl")
    from pyefun.excel import Excel

    原件 = tmp_path / "原件.xlsx"
    路径 = tmp_path / "旧页码.xlsx"
    簿 = 表格库.Workbook()
    簿.active.title = "上季"
    簿.active.sheet_state = "hidden"
    簿.create_sheet("本季")["A1"] = 12
    簿.active = 簿.create_sheet("下季")
    簿.save(原件)
    簿.close()
    # 模拟第三方导出文件中保留了已删除页面的编号。
    with ZipFile(原件) as 来源, ZipFile(路径, "w") as 输出:
        for 名称 in 来源.namelist():
            内容 = 来源.read(名称)
            if 名称 == "xl/workbook.xml":
                内容 = 内容.replace(b'activeTab="2"', b'activeTab="7"')
                if 全部隐藏:
                    内容 = 内容.replace(b'state="visible"', b'state="hidden"')
            输出.writestr(名称, 内容)

    表 = Excel()
    表.打开Excel(原件)
    try:
        assert 表.取当前sheet名称() == "下季"
        if 全部隐藏:
            with pytest.raises(ValueError, match="没有可见页"):
                表.打开Excel(路径)
            assert 表.取当前sheet名称() == "下季"
            return
        表.打开Excel(路径)
        assert 表.取当前sheet名称() == "本季"
        assert 表.取内容(1, 1) == 12
        表.保存(路径)
    finally:
        表.关闭()
    读回 = 表格库.load_workbook(路径)
    try:
        assert 读回.active.title == "本季"
        assert 读回["上季"].sheet_state == "hidden"
    finally:
        读回.close()


def test_xlsx_读到损坏的工作簿时关闭归档并保留原表(tmp_path, monkeypatch):
    读取 = pytest.importorskip("openpyxl.reader.excel")
    from pyefun.excel import Excel

    路径 = tmp_path / "缺少目录.xlsx"
    with ZipFile(路径, "w") as 包:
        包.writestr("说明.txt", "不是工作簿")
    归档 = []

    def 记录文件(*args, **kwargs):
        归档.append(ZipFile(*args, **kwargs))
        return 归档[-1]

    monkeypatch.setattr(读取, "ZipFile", 记录文件)
    表 = Excel()
    表.创建空白工作簿()
    try:
        表.置内容(1, 1, 12)
        with pytest.raises(KeyError, match="Content_Types"):
            表.打开Excel(路径)
        assert 表.取内容(1, 1) == 12
        assert 归档 and all(包.fp is None for 包 in 归档)
    finally:
        表.关闭()


@pytest.fixture
def 库存与图表():
    pytest.importorskip("openpyxl")
    from openpyxl.chart import BarChart, Reference

    from pyefun.excel import Excel

    表 = Excel()
    表.创建空白工作簿()
    表.置当前sheet名称("库存")
    表.置内容(1, 1, 12)
    图 = BarChart()
    图.add_data(Reference(表.取当前sheet对象(), min_col=1, min_row=1, max_row=1))
    表.wb.create_chartsheet("看板").add_chart(图)
    yield 表
    表.关闭()


@pytest.mark.parametrize("状态", ["hidden", "veryHidden"])
def test_xlsx_保留隐藏图表页并保护唯一可见页(tmp_path, 库存与图表, 状态):
    from pyefun.excel.excel_openpyxl2 import 表格

    原件 = tmp_path / "原件.xlsx"
    副本 = tmp_path / "副本.xlsx"
    表 = 库存与图表
    表.wb["看板"].sheet_state = 状态
    表.wb.create_sheet("底稿").sheet_state = "hidden"
    表.保存(原件)

    簿 = 表格()
    for 只读 in (True, False):
        簿.读取_工作簿对象(原件, 只读=只读)
        try:
            assert 簿.wb["看板"].sheet_state == 状态
        finally:
            簿.退出()
    表.打开Excel(原件)
    assert 表.wb["看板"].sheet_state == 状态
    with pytest.raises(ValueError, match="可见"):
        表.删除当前sheet("库存")
    表.保存(副本)
    with ZipFile(副本) as 包:
        根 = ElementTree.fromstring(包.read("xl/workbook.xml"))
        assert {页.get("name"): 页.get("state") for 页 in 根.findall(".//{*}sheet")} == {
            "库存": "visible",
            "看板": 状态,
            "底稿": "hidden",
        }


def test_xlsx_独立图表页不能替代最后的数据表(tmp_path, 库存与图表):
    路径 = tmp_path / "库存和图表.xlsx"
    表 = 库存与图表
    表.wb.active = 表.wb["看板"]
    表.保存(路径)
    表.关闭()

    表.打开Excel(路径)
    try:
        assert 表.取当前sheet名称() == "看板"
        for 当前 in ("库存", "看板"):
            表.置当前sheet(当前)
            with pytest.raises(ValueError, match="至少保留一张工作表"):
                表.删除当前sheet("库存")
            assert 表.取所有sheet名称() == ["库存", "看板"]
            assert 表.取当前sheet名称() == 当前
        表.保存(路径)
    finally:
        表.关闭()

    表.打开Excel(路径)
    try:
        assert 表.取所有sheet名称() == ["库存", "看板"]
        表.置当前sheet("看板")
        表.删除当前sheet()
        assert 表.取当前sheet名称() == "库存"
        assert 表.取内容(1, 1) == 12
    finally:
        表.关闭()


def test_xlsx_删除唯一可见页前先检查其他工作表(tmp_path):
    pytest.importorskip("openpyxl")
    from pyefun.excel.excel_openpyxl2 import 表格

    表 = 表格()
    表.创建空白工作簿()
    try:
        表.置当前sheet名称("明细")
        表.取当前sheet对象().sheet_state = "veryHidden"
        表.创建Sheet("汇总")
        with pytest.raises(ValueError, match="可见"):
            表.删除_当前工作表()
        assert 表.取当前sheet名称() == "汇总"
        assert 表.取所有sheet名称() == ["明细", "汇总"]
        表.保存(tmp_path / "汇总.xlsx")
        表.删除_当前工作表("明细")
        assert 表.取所有sheet名称() == ["汇总"]
    finally:
        表.关闭()


def test_xlsx_实际保存的样式与图片位置(tmp_path):
    pytest.importorskip("openpyxl")
    图片 = pytest.importorskip("PIL.Image")
    from openpyxl.styles import Alignment, Side

    from pyefun.excel.excel_openpyxl import Excel

    路径 = tmp_path / "报价.xlsx"
    图标 = tmp_path / "标识.png"
    图片.new("RGB", (4, 5), "blue").save(图标)
    表 = Excel()
    表.创建空白工作簿()
    表.置当前sheet名称("明细")
    表.创建Sheet("临时")
    表.置当前sheet("明细")
    表.删除当前sheet("临时")
    assert 表.取当前sheet名称() == "明细"
    with pytest.raises(ValueError, match="至少保留一张工作表"):
        表.删除当前sheet()
    with pytest.raises(KeyError):
        表.置当前sheet("不存在")
    表.置内容(1, 1, "产品")
    表.合并单元格("A1:B1")
    表.置内容(2, 2, 19.5)
    表.置列宽("B", 17.5)
    表.置行高(2, 24)
    表.置单元格背景颜色(2, 2, "FFCC00")
    表.置单元格对齐方式(2, 2, Alignment(horizontal="right", vertical="bottom"))
    表.置单元格字体风格(2, 2, "宋体", 14, True, True, True, "336699")
    表.置单元格边框(2, 2, left=Side(style="double", color="ABCDEF"))
    表.置图片(单元格位置="D3", 宽=30, 高=40, 图片路径=图标)
    表.保存(路径)
    表.关闭()

    表.打开Excel(路径)
    try:
        assert 表.取所有sheet名称() == ["明细"]
        assert (表.取行数(), 表.取列数()) == (2, 2)
        assert 表.取内容(1, 2) is None
        assert 表.取某行的所有内容(1) == ["产品", None]
        assert 表.取某列的所有内容(2) == [None, 19.5]
        工作表 = 表.取当前sheet对象()
        assert "A1:B1" in 工作表.merged_cells
        assert 工作表.column_dimensions["B"].width == 17.5
        assert 工作表.row_dimensions[2].height == 24
        单元格 = 工作表["B2"]
        assert 单元格.fill.fgColor.rgb.endswith("FFCC00")
        assert (单元格.alignment.horizontal, 单元格.alignment.vertical) == ("right", "bottom")
        assert 单元格.font.name == "宋体" and 单元格.font.sz == 14
        assert 单元格.font.bold and 单元格.font.italic and 单元格.font.strike
        assert 单元格.font.color.rgb.endswith("336699")
        assert 单元格.border.left.style == "double"
        assert 单元格.border.left.color.rgb.endswith("ABCDEF")
        assert 单元格.border.bottom.style == "thin"
    finally:
        表.关闭()

    with ZipFile(路径) as 内容:
        assert 内容.read("xl/media/image1.png") == 图标.read_bytes()
        绘图 = ElementTree.fromstring(内容.read("xl/drawings/drawing1.xml"))
    锚点 = 绘图.find("{*}oneCellAnchor")
    assert 锚点.findtext("{*}from/{*}row") == "2"
    assert 锚点.findtext("{*}from/{*}col") == "3"
    尺寸 = 锚点.find("{*}ext")
    # OOXML 以 EMU 保存尺寸，一个像素对应 9525 EMU。
    assert int(尺寸.get("cx")) == 30 * 9525 and int(尺寸.get("cy")) == 40 * 9525


def test_兼容工作表_位置与只读查找(tmp_path, capsys):
    pytest.importorskip("openpyxl")
    from pyefun.excel.excel_openpyxl2 import 表格

    路径 = tmp_path / "索引.xlsx"
    簿 = 表格()
    簿.创建_工作簿对象()
    簿.重命名_当前工作表("备份")
    簿.创建_工作表("目录", 位置=0)
    簿.创建_工作表("临时")
    簿.删除_当前工作表()
    assert 簿.查看_所有工作表名字() == ["目录", "备份"]
    簿.选择表("备份")
    簿.设置_默认工作表对象()
    assert 簿.获取_当前工作表_名称() == "目录"
    for 行, 数据 in enumerate((("名称", "数量"), ("茶", 8), ("茶", 10)), 1):
        for 列, 值 in enumerate(数据, 1):
            簿.写入_单元格内容(行, 列, 值)
    簿.填充_单元格颜色(1, 1, "蓝")
    簿.填充_单元格颜色(1, 2, "未知颜色")
    簿.保存_工作簿(路径)
    簿.退出()

    簿.读取_工作簿对象(路径, 只读=True)
    try:
        assert (簿.获取_工作表行数(), 簿.获取_工作表列数()) == (3, 2)
        assert 簿.获取_单元格内容(行=2, 列=2) == 8
        assert 簿.获取_关键字_行内容("茶", 1) == 簿.获取_某行所有值(2) == ["茶", 8]
        assert 簿.获取_关键字_行内容("茶", 1, 只取id=True) == 2
        assert 簿.获取_关键字_列内容("数量", 1, 只取id=True) == 2
        assert 簿.获取_关键字_列内容("数量", 1) == 簿.获取_某列的所有值(2) == ["数量", 8, 10]
        assert 簿.获取_关键字_行内容("缺失", 1) == "没有查询数据"
        assert 簿.获取_关键字_列内容("缺失", 1) == "没有查询数据"
        assert 簿.取当前sheet对象()["A1"].fill.fgColor.rgb.endswith("0000ff")
        assert 簿.取当前sheet对象()["B1"].fill.fgColor.rgb.endswith("ffffff")
        簿.获取_当前表格所有内容()
        assert capsys.readouterr().out.splitlines() == ["名称 数量", "茶 8", "茶 10"]
    finally:
        簿.退出()


def test_xls_多表与样式持久化(tmp_path, xls):
    路径 = str(tmp_path / "旧格式.xls")
    编辑路径 = str(tmp_path / "改动.xls")
    簿 = xls.创建Excel空工作簿()
    assert 簿.添加sheet("首页").取对象() is None
    簿.添加sheet("统计")
    簿.取sheet从名称("首页").置内容(0, 0, "目录")
    工作表 = 簿.取sheet从索引(1)
    字体 = xls.创建Excel字体(
        字体名称="宋体",
        轮廓=True,
        阴影=True,
        颜色=10,
        大小=13,
        下划线=True,
        斜体=True,
        粗体=True,
        删除线=True,
    )
    assert 字体.轮廓 and 字体.阴影 and 字体.下划线
    assert 字体.粗体 and 字体.斜体 and 字体.删除线
    assert (字体.字体名称, 字体.颜色, 字体.大小) == ("宋体", 10, 260)
    对齐 = xls.创建Excel对齐方式(水平方向=3, 垂直方向=0, 自动换行=True)
    assert (对齐.水平方向, 对齐.垂直方向, 对齐.自动换行) == (3, 0, 1)
    边框 = xls.创建Excel边框(1, 2, 3, 4, 8, 9, 10, 11)
    填充 = xls.创建Excel背景颜色(12)
    保护 = xls.创建Excel保护(单元格锁定=0, 公式隐藏=1)
    样式 = xls.创建Excel样式(字体, 对齐, 边框, 填充, 保护)
    assert 样式.字体 is 字体 and 样式.对齐方式 is 对齐
    assert 样式.边框 is 边框 and 样式.背景颜色 is 填充
    assert xls.创建Excel样式().对齐方式.自动换行 == 0
    工作表.置内容(0, 0, "合计", 样式)
    工作表.置内容(1, 1, 30)
    工作表.置列宽(0, 16)
    工作表.置行高(0, 25)
    簿.保存(路径)

    读取 = xls.打开Excel(路径, 编辑=True, 保留样式=True)
    assert 读取.取sheet数量() == 2 and 读取.取sheet名称() == ["首页", "统计"]
    assert 读取.取sheet从索引(0).取内容(0, 0) == "目录"
    表 = 读取.取sheet从名称("统计")
    assert 表.取名称() == "统计" and (表.取行数(), 表.取列数()) == (2, 2)
    assert 表.取行所有内容(0) == ["合计", ""]
    assert 表.取列所有内容(1) == ["", 30]
    原表 = 表.取对象()
    assert 原表.colinfo_map[0].width == 16 * 256
    assert 原表.rowinfo_map[0].height == 25 * 20
    格式 = 原表.book.xf_list[原表.cell_xf_index(0, 0)]
    读回字体 = 原表.book.font_list[格式.font_index]
    assert (读回字体.name, 读回字体.height, 读回字体.colour_index) == ("宋体", 260, 10)
    assert 读回字体.bold and 读回字体.italic and 读回字体.struck_out
    assert (格式.alignment.hor_align, 格式.alignment.vert_align) == (3, 0)
    assert 格式.alignment.text_wrapped
    assert 格式.border.left_line_style == 1 and 格式.border.bottom_colour_index == 11
    assert 格式.background.pattern_colour_index == 12
    assert not 格式.protection.cell_locked and 格式.protection.formula_hidden
    表.置内容(1, 1, 31)
    读取.保存(编辑路径)
    assert xls.打开Excel(编辑路径).取sheet从索引(1).取内容(1, 1) == 31
    assert xls.打开Excel(路径).取sheet从索引(1).取内容(1, 1) == 30


@pytest.mark.parametrize("复制失败", [False, True])
def test_xls_重开文件不能再保存上一份副本(tmp_path, xls, monkeypatch, 复制失败):
    for 店名 in ("上海", "南京"):
        簿 = xls.创建Excel空工作簿()
        簿.添加sheet("门店").置内容(0, 0, 店名)
        簿.保存(str(tmp_path / f"{店名}.xls"))
    处理 = xls.打开Excel(str(tmp_path / "上海.xls"), 编辑=True)
    处理.取sheet从索引(0).置内容(1, 0, 88)
    目标 = tmp_path / "南京.xls"
    原件 = 目标.read_bytes()
    if 复制失败:

        def 失败(簿):
            raise ValueError("复制失败")

        monkeypatch.setattr(xls, "copy", 失败)
        with pytest.raises(ValueError, match="复制失败"):
            处理.打开Excel(str(目标), 编辑=True)
    else:
        处理.打开Excel(str(目标))
    assert 处理.取sheet从名称("门店").取内容(0, 0) == "南京"
    with pytest.raises(AttributeError):
        处理.保存(str(目标))
    assert 目标.read_bytes() == 原件


def test_xls_文件和内存图片都嵌入工作簿(tmp_path, xls):
    图片 = pytest.importorskip("PIL.Image")
    from xlrd.compdoc import CompDoc

    路径 = tmp_path / "图片.xls"
    图标 = tmp_path / "图标.bmp"
    图片.new("RGB", (8, 5), "red").save(图标)
    缓冲 = BytesIO()
    图片.new("RGB", (4, 3), "green").save(缓冲, format="BMP")
    簿 = xls.创建Excel空工作簿()
    表 = 簿.添加sheet("图片")
    表.置内容(0, 0, "示例")
    表.置图片从文件(1, 1, filename=str(图标), x=2, y=3)
    表.置图片从数据(3, 1, data=缓冲.getvalue(), scale_x=2, scale_y=2)
    簿.保存(str(路径))
    assert xls.打开Excel(str(路径)).取sheet从名称("图片").取内容(0, 0) == "示例"
    # xlrd 不直接暴露图片，核验 BIFF 流内每张位图的尺寸、位深和像素。
    数据流 = CompDoc(路径.read_bytes()).get_named_stream("Workbook")
    for 位图, 宽, 高 in ((图标.read_bytes(), 8, 5), (缓冲.getvalue(), 4, 3)):
        像素偏移 = int.from_bytes(位图[10:14], "little")
        图像记录 = pack("<IHHHH", 12, 宽, 高, 1, 24) + 位图[像素偏移:]
        assert 数据流.count(图像记录) == 1


def test_早期xls读取不启用不支持的延迟加载(tmp_path, xls, monkeypatch):
    # BIFF2 的开始记录、左上角整数和结束记录。
    文件 = tmp_path / "早期.xls"
    文件.write_bytes(pack("<4H", 9, 4, 2, 16) + pack("<4H3xH", 2, 9, 0, 0, 36) + pack("<2H", 10, 0))
    输出 = StringIO()
    monkeypatch.setattr(xls.xlrd, "open_workbook", partial(xls.xlrd.open_workbook, logfile=输出))
    assert xls.打开Excel(str(文件)).取sheet从索引(0).取内容(0, 0) == 36
    assert "on_demand" not in 输出.getvalue()


@pytest.mark.parametrize("编辑", [False, True])
def test_xls_跨表复制保留位图位置缩放和分段像素(tmp_path, xls, 编辑):
    图片 = pytest.importorskip("PIL.Image")
    from xlrd.compdoc import CompDoc

    簿 = xls.创建Excel空工作簿()
    位图 = []
    for 索引, 大小 in enumerate(((8, 5), (101, 83))):
        页 = 簿.添加sheet(f"封面{索引}")
        页.置内容(0, 0, 索引)
        数据 = BytesIO()
        图片.new("RGB", 大小, "green").save(数据, format="BMP")
        页.置图片从数据(2, 1, 数据.getvalue(), x=5, y=3, scale_x=1.5, scale_y=2)
        # 由 xlwt 生成完整记录，包含定位信息和大图的续块。用它核对实际输出的 BIFF 流。
        位图.append(页.sheetw.bmp_rec)
    原件 = tmp_path / "源.xls"
    簿.保存(str(原件))
    读 = xls.打开Excel(str(原件), 编辑=编辑, 保留样式=编辑)
    原件.unlink()
    副本 = 读 if 编辑 else 读.复制为写操作excel()
    副本.取sheet从名称("封面1").置内容(1, 0, "已复核")
    for 次序 in (1, 2):
        输出 = tmp_path / f"复核{次序}.xls"
        副本.保存(str(输出))
        结果 = CompDoc(输出.read_bytes()).get_named_stream("Workbook")
        assert all(结果.count(图) == 1 for 图 in 位图)
        assert 结果.index(位图[0]) < 结果.index(位图[1])
        assert xls.打开Excel(str(输出)).取sheet从索引(1).取内容(1, 0) == "已复核"


def test_xls_位图记录止于完整像素且不读取下一条(xls):
    # 一行 2740 个像素，连同位图头需要两个 BIFF 块。
    首块 = pack("<4H2I4H", 0x7F, 8224, 9, 1, 8232, 12, 2740, 1, 1, 24) + bytes(8204)
    续块 = pack("<2H", 0x3C, 16) + bytes(16)
    结束 = pack("<2H", 10, 0)
    完整 = 首块 + 续块 + 结束
    assert xls._位图末尾(完整, 0, len(完整)) == len(首块) + len(续块)
    for 截止 in (0, 23, len(首块), len(首块) + 8):
        assert xls._位图末尾(完整, 0, 截止) is None
    assert xls._位图末尾(首块 + 结束, 0, len(首块 + 结束)) is None
    for 位置 in (4, 8, 16, 22):
        错误 = bytearray(完整)
        错误[位置] ^= 1
        assert xls._位图末尾(错误, 0, len(错误)) is None
