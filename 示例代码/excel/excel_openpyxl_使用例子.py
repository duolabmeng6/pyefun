"""用 openpyxl 生成两张成绩表，演示单元格样式、合并和插图。行列从 1 开始。"""

from pathlib import Path
from tempfile import TemporaryDirectory

from pyefun import 取随机数, 文本_取随机姓氏, 文本_取随机汉字


def 创建空白的工作簿导入数据(路径: Path) -> None:
    from pyefun.excel.excel_openpyxl import Excel

    表 = Excel()
    表.创建空白工作簿()
    for 序号, 名称 in enumerate(("一班班级数据", "二班班级数据")):
        if 序号 == 0:
            表.置当前sheet名称(名称)
        else:
            表.创建Sheet(名称)
        for 列, 表头 in enumerate(("学生名称", "学号", "语文成绩"), start=1):
            表.置内容(1, 列, 表头)
        for 行 in range(2, 52):
            表.置内容(行, 1, 文本_取随机姓氏() + 文本_取随机汉字(2))
            表.置内容(行, 2, 行 - 1)
            表.置内容(行, 3, 取随机数(60, 100))
    表.保存(路径)


def 读取excel数据(路径: Path, 输出: Path) -> None:
    from openpyxl.styles import Alignment

    from pyefun.excel.excel_openpyxl import Excel

    表 = Excel()
    表.打开Excel(路径)
    print(表.取所有sheet名称())
    表.置当前sheet("二班班级数据")
    print(表.取当前sheet名称(), 表.取行数(), 表.取列数())
    for 列 in "ABC":
        表.置列宽(列, 24)
    表.置行高(1, 30)
    for 列号 in (1, 2, 3):
        表.置单元格对齐方式(1, 列号, Alignment(horizontal="center", vertical="center"))
        表.置单元格字体风格(1, 列号, 字体大小=14, 加粗=True, 颜色="FF0000")
        表.置单元格边框(1, 列号)
    表.合并单元格("E1:G1")
    表.置内容(1, 5, "示例插图")
    表.置图片("E2", 100, 100, str(Path(__file__).resolve().parents[1] / "wxefun" / "1.jpg"))
    表.保存(输出)


if __name__ == "__main__":
    with TemporaryDirectory() as 临时目录:
        原表 = Path(临时目录) / "成绩.xlsx"
        创建空白的工作簿导入数据(原表)
        读取excel数据(原表, 原表.with_name("带样式.xlsx"))
