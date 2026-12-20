"""用 xlrd 和 xlwt 读写 XLS、计算平均年龄并插图。行列从 0 开始。"""

from io import BytesIO
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from pyefun import 取随机数, 文本_取随机姓氏, 文本_取随机汉字


def 写出excel(路径: Path) -> None:
    from pyefun.excel.excel_xlwr import (
        创建Excel字体,
        创建Excel对齐方式,
        创建Excel样式,
        创建Excel空工作簿,
    )

    表 = 创建Excel空工作簿()
    页 = 表.添加sheet("test")
    表头 = 创建Excel样式(字体=创建Excel字体(粗体=True))
    数字 = 创建Excel样式(对齐方式=创建Excel对齐方式())
    页.置内容(0, 1, "姓名", 表头)
    页.置内容(0, 2, "年龄", 表头)
    for 行, (姓名, 年龄) in enumerate([("张三", 50), ("李四", 30), ("王五", 40), ("赵六", 60)], 1):
        页.置内容(行, 1, 姓名)
        页.置内容(行, 2, 年龄, 数字)
    页.置内容(5, 0, "平均年龄", 表头)
    表.保存(str(路径))


def 读取excel(路径: Path) -> None:
    from pyefun.excel.excel_xlwr import 打开Excel

    表 = 打开Excel(str(路径))
    页 = 表.取sheet从名称("test")
    print(表.取sheet名称(), 表.取sheet数量())
    print(页.取名称(), 页.取行数(), 页.取列数())
    print(页.取行所有内容(1), 页.取列所有内容(2), 页.取内容(1, 2))


def 打开一个excel文件并且编辑(路径: Path, 输出: Path) -> None:
    from pyefun.excel.excel_xlwr import Excel对齐方式, 创建Excel对齐方式, 创建Excel样式, 打开Excel

    表 = 打开Excel(str(路径), 保留样式=True)
    年龄 = 表.取sheet从索引(0).取列所有内容(2)[1:-1]
    副本 = 表.复制为写操作excel()
    样式 = 创建Excel样式(对齐方式=创建Excel对齐方式(水平方向=Excel对齐方式.水平_右对齐))
    副本.取sheet从索引(0).置内容(5, 2, mean(年龄), 样式)
    副本.保存(str(输出))


def 导出一个列表(路径: Path) -> None:
    from pyefun.excel.excel_xlwr import (
        创建Excel字体,
        创建Excel样式,
        创建Excel空工作簿,
        创建Excel背景颜色,
        创建Excel边框,
    )

    表 = 创建Excel空工作簿()
    页 = 表.添加sheet("sheet")
    样式 = 创建Excel样式(
        字体=创建Excel字体(字体名称="微软雅黑", 大小=16),
        边框=创建Excel边框(1, 1, 1, 1),
        背景颜色=创建Excel背景颜色(5),
    )
    for 列, 名称 in enumerate(["姓名", "年龄"]):
        页.置内容(0, 列, 名称, 样式)
        页.置列宽(列, 30)
    页.置行高(0, 30)
    for 行 in range(1, 11):
        页.置内容(行, 0, 文本_取随机姓氏() + 文本_取随机汉字(2))
        页.置内容(行, 1, 取随机数(1, 100))
    表.保存(str(路径))


def 读入一个列表(路径: Path, 输出: Path) -> None:
    from PIL import Image

    from pyefun.excel.excel_xlwr import 打开Excel

    表 = 打开Excel(str(路径), 编辑=True, 保留样式=True)
    页 = 表.取sheet从索引(0)
    print("数据行数", 页.取行数() - 1)
    页.置行高(1, 90)
    色块 = BytesIO()
    Image.new("RGB", (100, 100), "#16847D").save(色块, format="BMP")
    页.置图片从数据(1, 2, 色块.getvalue())
    表.保存(str(输出))


if __name__ == "__main__":
    with TemporaryDirectory() as 临时目录:
        目录 = Path(临时目录)
        写出excel(目录 / "名单.xls")
        读取excel(目录 / "名单.xls")
        打开一个excel文件并且编辑(目录 / "名单.xls", 目录 / "平均值.xls")
        导出一个列表(目录 / "列表.xls")
        读入一个列表(目录 / "列表.xls", 目录 / "插图.xls")
