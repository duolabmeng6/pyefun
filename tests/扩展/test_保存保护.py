"""格式不支持新值时，旧工作簿和图片仍能打开。"""

from datetime import datetime, timezone
from io import BytesIO
from zipfile import ZipFile

import pytest


def test_OpenCV不能去掉路径末尾的目录标记后覆盖原图(tmp_path):
    pytest.importorskip("cv2")
    from pyefun.图像处理 import 图像操作类

    路径 = tmp_path / "原图.png"
    图像操作类().创建空白图片(10, 5).保存为文件(路径)
    原件 = 路径.read_bytes()
    with pytest.raises(IsADirectoryError):
        图像操作类().创建空白图片(5, 5).保存为文件(str(路径) + "/.")
    assert 路径.read_bytes() == 原件


def test_工作簿保存中途失败仍可重开(tmp_path):
    pytest.importorskip("openpyxl")
    from pyefun.excel import Excel

    路径 = tmp_path / "样本.xlsx"
    工作簿 = Excel()
    工作簿.创建空白工作簿()
    工作簿.置内容(1, 1, "原件")
    工作簿.保存(路径)
    原件 = 路径.read_bytes()
    工作簿.置内容(1, 2, datetime(2024, 1, 1, tzinfo=timezone.utc))
    with pytest.raises(TypeError):
        工作簿.保存(路径)
    工作簿.关闭()
    assert 路径.read_bytes() == 原件
    工作簿.打开Excel(路径)
    assert 工作簿.取内容(1, 1) == "原件"
    工作簿.关闭()
    assert list(tmp_path.iterdir()) == [路径]


@pytest.mark.parametrize("入口", ["修改尺寸", "压缩", "保存"])
def test_透明图片不能编码为JPEG时保留原件(tmp_path, 入口):
    from PIL import Image

    from pyefun.图像处理 import 图像操作PIL类
    from pyefun.图像处理.图像处理函数 import 图片_修改尺寸, 图片_压缩

    源, 目标 = tmp_path / "透明.png", tmp_path / "旧相片.jpg"
    Image.new("RGBA", (8, 8)).save(源)
    Image.new("RGB", (12, 12), "red").save(目标)
    旧图 = 目标.read_bytes()
    with pytest.raises(OSError):
        if 入口 == "修改尺寸":
            图片_修改尺寸(源, 目标, 4, 4)
        elif 入口 == "压缩":
            图片_压缩(源, 目标, mb=0)
        else:
            图片 = 图像操作PIL类()
            图片.加载图片(源)
            图片.保存为文件(目标)
    assert 目标.read_bytes() == 旧图
    with Image.open(目标) as 读回:
        读回.load()
        assert 读回.size == (12, 12)
    assert set(tmp_path.iterdir()) == {源, 目标}


def test_旧版工作簿中断时保留原件(tmp_path, monkeypatch):
    from pathlib import Path

    from pyefun.excel.excel_xlwr import 创建Excel空工作簿

    目标 = tmp_path / "账本.xls"
    工作簿 = 创建Excel空工作簿()
    工作簿.添加sheet("记录")
    工作簿.保存(str(目标))
    原件 = 目标.read_bytes()

    def 写到一半(path):
        Path(path).write_bytes(b"new")
        raise OSError("磁盘已满")

    monkeypatch.setattr(工作簿.wb, "save", 写到一半)
    with pytest.raises(OSError):
        工作簿.保存(str(目标))
    assert 目标.read_bytes() == 原件
    assert list(tmp_path.iterdir()) == [目标]


def test_工作簿仍支持文件流和只读模式(tmp_path):

    from pyefun.excel.excel_openpyxl2 import 表格

    文件 = tmp_path / "表.xlsx"
    工作簿 = 表格()
    工作簿.创建空白工作簿()
    工作簿.置内容(1, 1, "记事")
    流 = BytesIO()
    工作簿.保存(流)
    assert not 流.closed
    工作簿.关闭()
    文件.write_bytes(流.getvalue())
    工作簿.读取_工作簿对象(文件, 只读=True)
    with pytest.raises(TypeError):
        工作簿.保存_工作簿(tmp_path / "只读.xlsx")
    工作簿.关闭()
    assert list(tmp_path.iterdir()) == [文件]


def test_重开带图报价单后能反复保存和重试(tmp_path, monkeypatch):
    openpyxl = pytest.importorskip("openpyxl")
    图像 = pytest.importorskip("PIL.Image")

    from pyefun.excel.excel_openpyxl2 import 表格

    图标 = tmp_path / "蓝标.png"
    模板 = tmp_path / "报价模板.xlsx"
    图像.new("RGB", (6, 4), "blue").save(图标)
    簿 = 表格()
    簿.创建_工作簿对象()
    簿.置图片(图片路径=图标)
    簿.创建_工作表("明细")
    簿.置图片(图片路径=图标)
    簿.保存_工作簿(模板)
    簿.退出()

    簿.读取_工作簿对象(模板)
    副本 = tmp_path / "客户报价.xlsx"
    簿.置内容(1, 3, 100)
    簿.保存_工作簿(副本)
    原件 = 副本.read_bytes()
    簿.置内容(1, 3, 120)

    def 拒绝写入(*参数):
        raise OSError("无法提交文件")

    with monkeypatch.context() as 补丁:
        补丁.setattr("os.replace", 拒绝写入)
        with pytest.raises(OSError, match="无法提交文件"):
            簿.保存(副本)
    assert 副本.read_bytes() == 原件
    流 = BytesIO()
    簿.保存(流)
    簿.置内容(1, 3, 150)
    簿.保存(副本)
    簿.退出()

    for 文件, 金额 in ((BytesIO(原件), 100), (流, 120), (副本, 150)):
        with ZipFile(文件) as 归档:
            for 编号 in (1, 2):
                assert 归档.read(f"xl/media/image{编号}.png") == 图标.read_bytes()
        回读 = openpyxl.load_workbook(文件)
        assert 回读.active["C1"].value == 金额
        回读.close()
