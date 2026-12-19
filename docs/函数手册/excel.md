<!-- 由 scripts/manual.py 生成，请在源码中维护接口文档。 -->

# Excel 表格

[返回函数总索引](函数总索引.md)

签名中的 `=...` 表示参数可以省略。方法保留 `self` 和 `cls`，通过实例或类调用时无需手动传入。

本卷记录扩展源码。部分接口需要选装库、特定平台、外部工具或服务授权，收录不代表已完成真实环境验证。

## pyefun.excel

Excel 表格读写。默认使用 openpyxl，旧版 XLS 接口位于 excel_xlwr。

此入口显式导出 1 个名称。

## pyefun.excel.excel_openpyxl

使用 openpyxl 读写 XLSX 工作簿。

### 类 Excel

读写 XLSX 文件。先打开或创建工作簿，行号和列号均从 1 开始。

#### Excel.打开Excel

`打开Excel(self, 文件路径: str | PathLike[str]) -> None`

载入工作簿并选择活动工作表。

#### Excel.创建空白工作簿

`创建空白工作簿(self) -> None`

创建带一张工作表的内存工作簿。

#### Excel.置当前sheet名称

`置当前sheet名称(self, 名称: str) -> None`

修改当前工作表的标题。

#### Excel.取当前sheet对象

`取当前sheet对象(self) -> Worksheet`

返回当前的 openpyxl 工作表。

#### Excel.取当前sheet名称

`取当前sheet名称(self) -> str`

返回当前工作表的标题。

#### Excel.创建Sheet

`创建Sheet(self, 名称: str) -> None`

在末尾添加工作表并选中。

#### Excel.取所有sheet名称

`取所有sheet名称(self) -> list[str]`

按工作簿顺序返回标题列表。

#### Excel.保存

`保存(self, 文件路径: str | PathLike[str]) -> None`

写入 XLSX 文件，覆盖同名文件。

#### Excel.置当前sheet

`置当前sheet(self, 名称: str) -> None`

按名称选择工作表，名称不存在时抛出 KeyError。

#### Excel.取某列的所有内容

`取某列的所有内容(self, 第几列: int) -> list[Any]`

按行返回指定列的值，空单元格用 None 表示。

#### Excel.取某行的所有内容

`取某行的所有内容(self, 第几行: int) -> list[Any]`

按列返回指定行的值，空单元格用 None 表示。

#### Excel.置图片

`置图片(self, 单元格位置: str=..., 宽: int=..., 高: int=..., 图片路径: str | PathLike[str]=...) -> None`

用单元格地址作为图片锚点，宽高以像素为单位。

#### Excel.置内容

`置内容(self, 行: int, 列: int, 内容: Any) -> None`

向指定行列的单元格写入值。

#### Excel.取内容

`取内容(self, 行: int, 列: int) -> Any`

读取单元格的值，空单元格返回 None。

#### Excel.取行数

`取行数(self) -> int`

返回已使用的最大行号。

#### Excel.取列数

`取列数(self) -> int`

返回已使用的最大列号。

#### Excel.置列宽

`置列宽(self, 列: str, 宽度: float) -> None`

按列字母设置宽度，例如 A。

#### Excel.置行高

`置行高(self, 行: int, 高度: float) -> None`

按行号设置高度，单位为磅。

#### Excel.合并单元格

`合并单元格(self, 范围: str=...) -> None`

合并指定区域，仅保留左上角的值。

#### Excel.置单元格背景颜色

`置单元格背景颜色(self, 行: int, 列: int, 颜色: str=...) -> None`

使用十六进制 RGB 颜色填充背景。

#### Excel.置单元格对齐方式

`置单元格对齐方式(self, 行: int, 列: int, 对齐方式: Alignment | None=...) -> None`

传入 Alignment 指定对齐方式，默认水平和垂直两端对齐。

#### Excel.置单元格字体风格

`置单元格字体风格(self, 行: int, 列: int, 字体名称: str=..., 字体大小: float=..., 加粗: bool=..., 斜体: bool=..., 删除线: bool=..., 颜色: str=...) -> None`

设置字体、字号和颜色等格式。

#### Excel.置单元格边框

`置单元格边框(self, 行: int, 列: int, left: Side=..., right: Side=..., top: Side=..., bottom: Side=...) -> None`

按左、右、上、下顺序设置边框，默认黑色细线。

#### Excel.删除当前sheet

`删除当前sheet(self, sheet名称: str | None=...) -> None`

删除指定表或当前表，移除最后一张工作表时抛出 ValueError。

#### Excel.关闭

`关闭(self) -> None`

释放工作簿资源，关闭前应自行保存。

## pyefun.excel.excel_openpyxl2

兼容旧版表格接口，行列从 1 开始，工作表位置从 0 开始。

### 类 表格

在 Excel 上保留旧式工作表名称与按关键字查找方法。

#### 表格.创建_工作簿对象

`创建_工作簿对象(self) -> None`

创建空工作簿并选择默认表。

#### 表格.查看_所有工作表名字

`查看_所有工作表名字(self) -> list[str]`

按原顺序取全部表名。

#### 表格.获取_当前工作表_名称

`获取_当前工作表_名称(self) -> str`

返回当前表名。

#### 表格.获取_工作表行数

`获取_工作表行数(self) -> int`

读取已使用的最大行号。

#### 表格.获取_工作表列数

`获取_工作表列数(self) -> int`

读取已使用的最大列号。

#### 表格.获取_单元格内容

`获取_单元格内容(self, 行: int, 列: int) -> Any`

从 1 开始按行列读取单元格内容。

#### 表格.退出

`退出(self) -> None`

关闭工作簿，修改需提前保存。

#### 表格.创建_工作表

`创建_工作表(self, 工作表名称: str, 位置: int | None=...) -> None`

在指定索引插入工作表并选中，默认追加到末尾。

#### 表格.读取_工作簿对象

`读取_工作簿对象(self, path: str | PathLike[str], 只读: bool=...) -> None`

载入工作簿并选中第一张表。只读模式下不支持修改。

#### 表格.设置_默认工作表对象

`设置_默认工作表对象(self) -> None`

切换到第一张工作表。

#### 表格.选择表

`选择表(self, 表名: str) -> None`

切换到指定名称的工作表。

#### 表格.获取_关键字_行内容

`获取_关键字_行内容(self, 关键字: Any, 关键列: int, 只取id: bool=...) -> int | list[Any] | str`

在指定列查找首个相等值，返回整行、行号或“没有查询数据”。

#### 表格.获取_关键字_列内容

`获取_关键字_列内容(self, 关键字: Any, 关键列: int, 只取id: bool=...) -> int | list[Any] | str`

历史参数“关键列”指行号，返回首个匹配列、列号或“没有查询数据”。

#### 表格.获取_某列的所有值

`获取_某列的所有值(self, 列: int) -> list[Any]`

按行读取一列。

#### 表格.获取_某行所有值

`获取_某行所有值(self, 行: int) -> list[Any]`

按列读取一行。

#### 表格.重命名_当前工作表

`重命名_当前工作表(self, 新表名: str) -> None`

修改当前表名。

#### 表格.写入_单元格内容

`写入_单元格内容(self, 行: int, 列: int, 值: Any) -> None`

按行列写入值。

#### 表格.获取_当前表格所有内容

`获取_当前表格所有内容(self) -> None`

逐行打印当前工作表。

#### 表格.填充_单元格颜色

`填充_单元格颜色(self, 行: int, 列: int, 颜色: str) -> None`

接受白、黑、红、黄、绿、蓝，其他名称按白色处理。

#### 表格.保存_工作簿

`保存_工作簿(self, 文件名: str | PathLike[str]) -> None`

保存工作簿，覆盖同名文件。

#### 表格.删除_当前工作表

`删除_当前工作表(self, 工作表名: str | None=...) -> None`

删除指定或当前工作表，至少保留一张表。

## pyefun.excel.excel_xlwr

兼容旧版 XLS 文件。XLSX 请使用 excel_openpyxl。

### 类 Excel（excel_xlwr）

打开 XLS 格式工作簿，编辑模式使用可写副本。

#### Excel.打开Excel（excel_xlwr）

`打开Excel(self, 文件路径: str, 编辑: bool=..., 保留样式: bool=...) -> None`

读取 XLS 工作簿，编辑和保留格式均默认关闭。

#### Excel.复制为写操作excel

`复制为写操作excel(self) -> Excel写工作簿`

用当前读取的工作簿生成可写副本。

#### Excel.取sheet从索引

`取sheet从索引(self, 索引: int) -> ExcelSheet`

索引从0开始

#### Excel.取sheet从名称

`取sheet从名称(self, 名称: str) -> ExcelSheet`

按表名定位工作表。

#### Excel.取sheet数量

`取sheet数量(self) -> int`

返回工作表数量。

#### Excel.取sheet名称

`取sheet名称(self) -> list[str]`

按顺序返回所有表名。

#### Excel.保存（excel_xlwr）

`保存(self, 文件路径: str) -> None`

写出 XLS 文件，覆盖同名文件。

### 类 ExcelSheet

XLS 工作表，行、列从 0 开始。新建工作表只能写，未启用编辑时只能读。

#### ExcelSheet.__init__

`__init__(self, sheet: xlrd.sheet.Sheet | None=..., sheetw: xlwt.Worksheet | None=...) -> None`

#### ExcelSheet.取对象

`取对象(self) -> xlrd.sheet.Sheet | None`

返回原始读取对象，新建表为 None。

#### ExcelSheet.取行数

`取行数(self) -> int`

读取有数据的行数。

#### ExcelSheet.取列数

`取列数(self) -> int`

读取最大列数。

#### ExcelSheet.取名称

`取名称(self) -> str`

返回表名。

#### ExcelSheet.取行所有内容

`取行所有内容(self, 行: int) -> list[Any]`

按列读取指定行。

#### ExcelSheet.取列所有内容

`取列所有内容(self, 列: int) -> list[Any]`

按行读取指定列。

#### ExcelSheet.取内容

`取内容(self, 行: int, 列: int) -> Any`

按行列取单元格的值。

#### ExcelSheet.置内容

`置内容(self, 行: int, 列: int, 内容: Any, 样式: xlwt.XFStyle | None=...) -> None`

向可写表中写入内容和可选样式。

#### ExcelSheet.置列宽

`置列宽(self, 列: int, 宽度: int) -> None`

设置列宽，单位为默认字体的字符宽度。

#### ExcelSheet.置行高

`置行高(self, 行: int, 高度: int) -> None`

设置行高，单位为磅。

#### ExcelSheet.置图片从文件

`置图片从文件(self, row: int, col: int, filename: str, x: int=..., y: int=..., scale_x: float=..., scale_y: float=...) -> None`

从 BMP 文件插图，x、y 为像素偏移量。

#### ExcelSheet.置图片从数据

`置图片从数据(self, row: int, col: int, data: bytes, x: int=..., y: int=..., scale_x: float=..., scale_y: float=...) -> None`

从 BMP 字节串插图，支持分方向缩放。

### 类 Excel写工作簿

封装 xlwt 工作簿。省略 wb 时创建独立实例。

#### Excel写工作簿.__init__

`__init__(self, wb: xlwt.Workbook | None=...) -> None`

#### Excel写工作簿.添加sheet

`添加sheet(self, 名称: str) -> ExcelSheet`

按名称新增可写工作表。

#### Excel写工作簿.取sheet从名称

`取sheet从名称(self, 名称: str) -> ExcelSheet`

按表名定位工作表。

#### Excel写工作簿.取sheet从索引

`取sheet从索引(self, 索引: int) -> ExcelSheet`

按从 0 开始的索引取可写工作表。

#### Excel写工作簿.保存

`保存(self, 文件路径: str) -> None`

写出 XLS 文件，覆盖同名文件。

### 类 Excel字体

设置 XLS 字体及样式。

#### Excel字体.轮廓（读属性）

`轮廓(self) -> bool`

是否显示轮廓。

#### Excel字体.轮廓（写属性）

`轮廓(self, value: bool) -> None`

设置轮廓。

#### Excel字体.阴影（读属性）

`阴影(self) -> bool`

是否显示阴影。

#### Excel字体.阴影（写属性）

`阴影(self, value: bool) -> None`

设置阴影。

#### Excel字体.字体名称（读属性）

`字体名称(self) -> str`

返回字体名称。

#### Excel字体.字体名称（写属性）

`字体名称(self, value: str) -> None`

设置字体名称。

#### Excel字体.颜色（读属性）

`颜色(self) -> int`

返回调色板索引。

#### Excel字体.颜色（写属性）

`颜色(self, value: int) -> None`

设置颜色。

#### Excel字体.大小（读属性）

`大小(self) -> int`

返回字号的二十分之一磅计数。

#### Excel字体.大小（写属性）

`大小(self, value: int) -> None`

设置字号，单位为磅。

#### Excel字体.下划线（读属性）

`下划线(self) -> int`

返回下划线样式。

#### Excel字体.下划线（写属性）

`下划线(self, value: int) -> None`

设置下划线。

#### Excel字体.斜体（读属性）

`斜体(self) -> bool`

是否使用斜体。

#### Excel字体.斜体（写属性）

`斜体(self, value: bool) -> None`

设置斜体。

#### Excel字体.粗体（读属性）

`粗体(self) -> bool`

是否使用粗体。

#### Excel字体.粗体（写属性）

`粗体(self, value: bool) -> None`

设置粗体。

#### Excel字体.删除线（读属性）

`删除线(self) -> bool`

是否显示删除线。

#### Excel字体.删除线（写属性）

`删除线(self, value: bool) -> None`

设置删除线。

### 类 Excel对齐方式

提供 BIFF 水平和垂直对齐常量。

#### Excel对齐方式.水平方向（读属性）

`水平方向(self) -> int`

水平对齐常量。

#### Excel对齐方式.水平方向（写属性）

`水平方向(self, value: int) -> None`

设置水平方向。

#### Excel对齐方式.垂直方向（读属性）

`垂直方向(self) -> int`

垂直对齐常量。

#### Excel对齐方式.垂直方向（写属性）

`垂直方向(self, value: int) -> None`

设置垂直方向。

#### Excel对齐方式.自动换行（读属性）

`自动换行(self) -> int`

返回换行标识，1 为启用。

#### Excel对齐方式.自动换行（写属性）

`自动换行(self, value: int) -> None`

设置自动换行。

### 类 Excel样式

封装工作表单元格格式。

#### Excel样式.字体（读属性）

`字体(self) -> xlwt.Font`

获取字体对象。

#### Excel样式.字体（写属性）

`字体(self, value: xlwt.Font) -> None`

设置字体。

#### Excel样式.对齐方式（读属性）

`对齐方式(self) -> xlwt.Alignment`

获取对齐设置。

#### Excel样式.对齐方式（写属性）

`对齐方式(self, value: xlwt.Alignment) -> None`

设置对齐方式。

#### Excel样式.边框（读属性）

`边框(self) -> xlwt.Borders`

获取边框样式。

#### Excel样式.边框（写属性）

`边框(self, value: xlwt.Borders) -> None`

设置边框。

#### Excel样式.背景颜色（读属性）

`背景颜色(self) -> xlwt.Pattern`

获取填充样式。

#### Excel样式.背景颜色（写属性）

`背景颜色(self, value: xlwt.Pattern) -> None`

设置背景颜色。

### 打开Excel

`打开Excel(文件路径: str, 编辑: bool=..., 保留样式: bool=...) -> Excel`

读取 XLS 工作簿，编辑和保留格式均默认关闭。

### 创建Excel空工作簿

`创建Excel空工作簿() -> Excel写工作簿`

创建一个空白的工作簿

### 创建Excel字体

`创建Excel字体(字体名称: str=..., 轮廓: bool=..., 阴影: bool=..., 颜色: int=..., 大小: int=..., 下划线: bool=..., 斜体: bool=..., 粗体: bool=..., 删除线: bool=...) -> Excel字体`

创建字体，大小以磅为单位，颜色为调色板索引。

### 创建Excel对齐方式

`创建Excel对齐方式(水平方向: int=..., 垂直方向: int=..., 自动换行: bool=...) -> Excel对齐方式`

创建对齐设置，默认水平和垂直居中。

### 创建Excel边框

`创建Excel边框(左边边框: int=..., 右边边框: int=..., 顶边边框: int=..., 底边边框: int=..., 左边颜色: int=..., 右边颜色: int=..., 顶边颜色: int=..., 底边颜色: int=...) -> xlwt.Borders`

为四条边分别设置线型和颜色索引。

### 创建Excel背景颜色

`创建Excel背景颜色(颜色索引: int | None=...) -> xlwt.Pattern`

使用调色板索引填充，None 表示不填充。

### 创建Excel保护

`创建Excel保护(单元格锁定: int=..., 公式隐藏: int=...) -> xlwt.Protection`

配置单元格锁定与公式隐藏标记。

### 创建Excel样式

`创建Excel样式(字体: Excel字体 | None=..., 对齐方式: Excel对齐方式 | None=..., 边框: xlwt.Borders | None=..., 背景颜色: xlwt.Pattern | None=..., 保护: xlwt.Protection | None=...) -> Excel样式`

组合各项格式，省略的部分按次创建独立默认值。
