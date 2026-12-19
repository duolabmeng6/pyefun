<!-- 由 scripts/manual.py 生成，请在源码中维护接口文档。 -->

# 浏览器自动化

[返回函数总索引](函数总索引.md)

签名中的 `=...` 表示参数可以省略。方法保留 `self` 和 `cls`，通过实例或类调用时无需手动传入。

本卷记录扩展源码。部分接口需要选装库、特定平台、外部工具或服务授权，收录不代表已完成真实环境验证。

## pyefun.seleniumUtil

兼容旧版 Selenium 浏览器及键盘常量导入。

此模块没有直接声明公开函数或类，动态导入与第三方接口不在此展开。

## pyefun.seleniumUtil.browserUtil

使用 Selenium 4 启动本地或远程浏览器，驱动由调用方负责关闭。

### 取md5

`取md5(内容: str) -> str`

返回 UTF-8 文本的 MD5 十六进制标识，仅用于非安全用途。

### 浏览器_获取远程chrome

`浏览器_获取远程chrome(server_url: str=...) -> WebDriver`

在指定的远程 Selenium 节点创建 Chrome 会话。

### 浏览器_获取本地chrome

`浏览器_获取本地chrome() -> WebDriver`

使用 Selenium 自带的驱动管理器启动 Chrome。

### 浏览器_获取本地Firefox

`浏览器_获取本地Firefox() -> WebDriver`

启动本地无头 Firefox。

### 浏览器_是否就绪

`浏览器_是否就绪(远程浏览器地址: str=...) -> bool`

检查 Selenium 节点的状态，连接或响应异常时返回 False。

### 浏览器窗口最大化

`浏览器窗口最大化(driver: WebDriver) -> None`

最大化窗口，驱动无法最大化时改设为 1920 × 1080。

### get_path_exists

`get_path_exists(path: Iterable[str]) -> str`

返回第一个存在的路径，没有匹配时返回空字符串。

### 浏览器_函数计算环境初始化

`浏览器_函数计算环境初始化() -> str | bool`

在当前目录和 /opt 检查部署的浏览器及驱动，缺失时抛出文件或权限异常。

### 输出

`输出(str: str) -> None`

在 Windows 上打印消息，其他系统写入模块日志。

### 浏览器_自动获取chrome

`浏览器_自动获取chrome() -> WebDriver`

Windows 使用本地浏览器，其他系统以无头模式使用预设或默认驱动。

## pyefun.seleniumUtil.seleniumUtil

Selenium 4 浏览器、元素操作和 WebDriver 键盘常量。

### 下载文件

`下载文件(url: str, save_file_path: str | Path | None=...) -> str | Path | None`

下载到指定路径，网络失败时返回 None。省略路径则使用 URL 的文件名。

### 浏览器初始化本地环境

`浏览器初始化本地环境() -> str | None`

返回 PATH 中的 chromedriver，未找到时返回 None，启动时交由 Selenium Manager 处理。

### 类 浏览器类

管理一个 WebDriver 会话。用完请调用退出。

#### 浏览器类.远程浏览器是否就绪

`远程浏览器是否就绪(self, 远程浏览器地址: str=...) -> bool`

检查远程节点是否已就绪。

#### 浏览器类.获取远程chrome

`获取远程chrome(self, server_url: str=...) -> WebDriver`

用无头模式启动远程 Chrome。

#### 浏览器类.获取本地chrome

`获取本地chrome(self, 驱动路径: str=..., chrome_options: webdriver.ChromeOptions | None=...) -> WebDriver`

按驱动路径和浏览器选项创建会话。

#### 浏览器类.获取本地Firefox

`获取本地Firefox(self) -> WebDriver`

创建本地无头 Firefox 会话。

#### 浏览器类.打开chrome

`打开chrome(self, 驱动路径: str=..., 无痕模式: bool=..., 无头模式: bool=..., 隐藏自动化提示: bool=..., 隐藏滚动条: bool=..., 禁止加载图片: bool=..., 禁用插件: bool=..., 禁止Javascript: bool=..., 禁用JAVA: bool=..., 禁止密码保存提示: bool=..., 禁用弹窗: bool=..., 禁止策略化: bool=..., 初始运行: bool=..., 沙盒运行: bool=..., user_agent: str=..., 代理: str=..., 编码: str=..., 禁止使用GPU: bool=..., 谷歌浏览器路径: str=..., 谷歌浏览器数据目录: str=...) -> bool`

按指定选项创建 Chrome 会话，代理可写为主机名和端口。

````text
禁用弹窗会恢复浏览器对自动弹出窗口的拦截，不影响网页内的对话框。
禁止Javascript 限制网页脚本。现代 Chrome 已移除 Java 插件，禁用JAVA 仅为兼容旧调用。
初始运行请求显示首次运行向导，具体界面由浏览器版本和运行模式决定。
````

#### 浏览器类.隐藏特征

`隐藏特征(self) -> None`

兼容原有 Chrome 专用接口。

#### 浏览器类.下载隐藏特征文件

`下载隐藏特征文件(self) -> None`

旧版脚本资源下载入口。

#### 浏览器类.浏览网页

`浏览网页(self, URL地址: str, 隐藏Navigator: bool=...) -> bool`

在当前窗口打开指定网址。

#### 浏览器类.等待元素加载

`等待元素加载(self, By元素类型: int=..., 元素名称: str=..., 等待秒数: float=...) -> bool`

成功返回真,失败返回假 ,By元素类型参数0是css_selector 谷歌直接复制 1 是id属性 2是name属性, 3 是链接名称 4是xpath属性 5是class_name属性 6是tag_name属性 7,模糊 链接名称

#### 浏览器类.等待元素显示

`等待元素显示(self, 等待时间: float=..., className: str=...) -> bool`

按类名等待指定秒数，超时返回 False。

#### 浏览器类.取页面标题

`取页面标题(self) -> str`

读取当前页面标题。

#### 浏览器类.取页面链接

`取页面链接(self) -> str`

读取当前页面 URL。

#### 浏览器类.取页面源码

`取页面源码(self) -> str`

读取当前页面的 HTML。

#### 浏览器类.关闭当前页面

`关闭当前页面(self) -> bool`

如果只有一个页面标签则会关闭浏览器

#### 浏览器类.退出

`退出(self) -> bool`

关闭浏览器

#### 浏览器类.全屏

`全屏(self) -> bool`

等于按了F11 浏览器窗口全屏显示

#### 浏览器类.置浏览器宽度高度

`置浏览器宽度高度(self, 宽度: int | None, 高度: int | None) -> bool`

按像素设置窗口尺寸。

#### 浏览器类.后退

`后退(self) -> bool`

控制浏览器后退

#### 浏览器类.前进

`前进(self) -> bool`

控制浏览器前进

#### 浏览器类.刷新页面

`刷新页面(self) -> bool`

重新加载当前页面。

#### 浏览器类.进入Frame页面

`进入Frame页面(self, Frame标识: str | int | WebElement) -> bool`

默认可以直接取表单的id 或name属性。如果iframe没有可用的id和name属性可以通过定位获取的标识直接传入

#### 浏览器类.置最外层Frame框架

`置最外层Frame框架(self) -> None`

切换到顶层文档。

#### 浏览器类.置上一层Frame框架

`置上一层Frame框架(self) -> None`

切换到父框架。

#### 浏览器类.退出Frame页面

`退出Frame页面(self) -> bool`

切换回顶层文档并返回 True。

#### 浏览器类.取所有页面句柄

`取所有页面句柄(self) -> list[str]`

返回所有窗口的句柄到当前会话

#### 浏览器类.取当前页面句柄

`取当前页面句柄(self) -> str`

获得当前窗口句柄

#### 浏览器类.切换页面

`切换页面(self, 页面句柄: str) -> bool`

用于不同窗口的切换

#### 浏览器类.提示框同意

`提示框同意(self) -> bool`

接受现有警告框

#### 浏览器类.提示框取消

`提示框取消(self) -> bool`

解散现有警告框

#### 浏览器类.提示框发送文本

`提示框发送文本(self, 内容: str) -> bool`

发送文本至警告框。keysToSend：将文本发送至警告框

#### 浏览器类.提示框取文本

`提示框取文本(self) -> str`

返回 alert/confirm/prompt 中的文字信息

#### 浏览器类.提示框置焦点

`提示框置焦点(self) -> Alert`

返回当前提示框对象。

#### 浏览器类.取元素从id

`取元素从id(self, id: str | int) -> 浏览器元素操作 | Literal[False]`

返回首个匹配元素，没有匹配时返回 False。

#### 浏览器类.取元素从name

`取元素从name(self, name: str) -> list[浏览器元素操作]`

通过元素name定位,匹配多个则返回对象列表

#### 浏览器类.取元素从xpath

`取元素从xpath(self, xpath: str) -> list[浏览器元素操作]`

通过xpath表达式定位,匹配多个则返回对象列表

#### 浏览器类.取元素从link_text

`取元素从link_text(self, text: str) -> list[浏览器元素操作]`

通过完整超链接定位,匹配多个则返回对象列表

#### 浏览器类.取元素从partial_link_text

`取元素从partial_link_text(self, text: str) -> list[浏览器元素操作]`

通过部分链接定位,匹配多个则返回对象列表

#### 浏览器类.取元素从tag_name

`取元素从tag_name(self, tagname: str) -> list[浏览器元素操作]`

通过标签定位,匹配多个则返回对象列表

#### 浏览器类.取元素从class_name

`取元素从class_name(self, name: str) -> list[浏览器元素操作]`

通过类名进行定位,匹配多个则返回对象列表

#### 浏览器类.取元素从css_selector

`取元素从css_selector(self, css: str) -> list[浏览器元素操作]`

通过css选择器进行定位,匹配多个则返回对象列表

#### 浏览器类.最大化

`最大化(self) -> bool`

浏览器窗口最大化

#### 浏览器类.最小化

`最小化(self) -> bool`

浏览器窗口最小化

#### 浏览器类.取名称

`取名称(self) -> str`

查看浏览器的名字

#### 浏览器类.取窗口坐标

`取窗口坐标(self) -> dict`

获取当前窗口的坐标

#### 浏览器类.取窗口矩形

`取窗口矩形(self) -> dict`

获取窗口的x，y坐标以及当前窗口的高度和宽度

#### 浏览器类.取窗口宽度高度

`取窗口宽度高度(self) -> dict`

获取当前窗口的尺寸

#### 浏览器类.取所有Cookie

`取所有Cookie(self) -> list[dict]`

获得所有cookie信息

#### 浏览器类.取指定Cookie

`取指定Cookie(self, name: str) -> dict | None`

返回字典的key为“name”的cookie信息

#### 浏览器类.添加Cookie

`添加Cookie(self, cookie_dict: dict) -> bool`

添加cookie。“cookie_dict”指字典对象，必须有name 和value 值

#### 浏览器类.删除指定Cookie

`删除指定Cookie(self, name: str) -> bool`

删除cookie信息。“name”是要删除的cookie的名称

#### 浏览器类.删除所有Cookie

`删除所有Cookie(self) -> bool`

删除所有cookie信息

#### 浏览器类.运行JS

`运行JS(self, *args: Any) -> Any`

执行 JavaScript，参数按位置传入。

#### 浏览器类.运行JS异步

`运行JS异步(self, *args: Any) -> Any`

执行js代码

#### 浏览器类.新建页面

`新建页面(self, URL: str) -> bool`

通过javascript打开新页面

#### 浏览器类.置滚动条位置

`置滚动条位置(self, 横向: int=..., 纵向: int=...) -> bool`

通过javascript设置浏览器窗口的滚动条位置

#### 浏览器类.滚动条靠左

`滚动条靠左(self) -> bool`

通过javascript设置浏览器窗口的滚动条位置

#### 浏览器类.滚动条靠右

`滚动条靠右(self) -> bool`

通过javascript设置浏览器窗口的滚动条位置

#### 浏览器类.滚动条靠顶

`滚动条靠顶(self) -> bool`

通过javascript设置浏览器窗口的滚动条位置

#### 浏览器类.滚动条靠底

`滚动条靠底(self) -> bool`

通过javascript设置浏览器窗口的滚动条位置

#### 浏览器类.窗口截图保存

`窗口截图保存(self, 保存地址: str) -> bool`

将当前窗口的屏幕快照保存到PNG图像文件中

#### 浏览器类.截图保存

`截图保存(self, 保存地址: str) -> bool`

用于截取当前窗口，并把图片保存到本地

#### 浏览器类.截图base64

`截图base64(self) -> str`

以base64编码的字符串获取当前窗口的屏幕快照

#### 浏览器类.截图png

`截图png(self) -> bytes`

以二进制数据获取当前窗口的屏幕快照。

#### 浏览器类.置页面超时时间

`置页面超时时间(self, 秒数: float) -> bool`

设置等待页面加载完成的时间

#### 浏览器类.置JS超时时间

`置JS超时时间(self, 秒数: float) -> bool`

设置脚本在执行过程中应等待的时间

#### 浏览器类.置浏览器位置

`置浏览器位置(self, 左边: int | None=..., 顶边: int | None=..., 宽度: int | None=..., 高度: int | None=...) -> bool`

设置窗口的x，y坐标以及当前窗口的高度和宽度。

#### 浏览器类.鼠标抬起

`鼠标抬起(self) -> bool`

释放按住的鼠标键

### 类 浏览器元素操作

封装 Selenium 元素查找结果及其所在的浏览器。

#### 浏览器元素操作.__init__

`__init__(self, 浏览器: WebDriver, 元素: WebElement) -> None`

#### 浏览器元素操作.清空

`清空(self) -> bool`

清空输入框。

#### 浏览器元素操作.输入

`输入(self, *args: str) -> bool`

向当前元素发送文本、文件路径或键盘常量。

#### 浏览器元素操作.键盘指定输入

`键盘指定输入(self, 键值: str) -> bool`

将键发送到元素,可以使用 键盘_*

#### 浏览器元素操作.点击

`点击(self) -> bool`

单击当前元素。

#### 浏览器元素操作.提交表单

`提交表单(self) -> bool`

提交元素所属的表单。

#### 浏览器元素操作.取属性值

`取属性值(self, 属性名称: str) -> str | None`

获取元素属性值,如：value,str,img等属性

#### 浏览器元素操作.取CSS属性值

`取CSS属性值(self, 属性名称: str) -> str`

获取CSS属性值

#### 浏览器元素操作.取坐标

`取坐标(self) -> dict`

返回元素的 x 和 y 坐标。

#### 浏览器元素操作.取宽度高度

`取宽度高度(self) -> dict`

返回元素的宽高。

#### 浏览器元素操作.是否显示可见

`是否显示可见(self) -> bool`

判断元素是否显示

#### 浏览器元素操作.是否选中

`是否选中(self) -> bool`

判断元素是否选中状态

#### 浏览器元素操作.是否启用

`是否启用(self) -> bool`

返回元素是否可操作。

#### 浏览器元素操作.取文本

`取文本(self) -> str`

获取文本

#### 浏览器元素操作.取源码

`取源码(self) -> str | None`

返回元素的内部 HTML。

#### 浏览器元素操作.取标签名称

`取标签名称(self) -> str`

返回元素的tagName

#### 浏览器元素操作.鼠标悬停

`鼠标悬停(self) -> bool`

执行鼠标悬停操作,一些网页鼠标悬停后才会加载下拉列表

#### 浏览器元素操作.鼠标右键按下

`鼠标右键按下(self) -> bool`

在当前元素触发右键菜单。

#### 浏览器元素操作.鼠标双击

`鼠标双击(self) -> bool`

双击当前元素。

#### 浏览器元素操作.鼠标左键按住

`鼠标左键按住(self) -> bool`

按下鼠标左键在一个元素上

#### 浏览器元素操作.鼠标拖动

`鼠标拖动(self, 目标标识: WebElement) -> bool`

鼠标拖动(d.标识)

#### 浏览器元素操作.鼠标拖动距离

`鼠标拖动距离(self, X偏移量: int, Y偏移量: int) -> bool`

然后移至目标偏移量并释放鼠标按钮

#### 浏览器元素操作.鼠标原地偏移

`鼠标原地偏移(self, X偏移量: int, Y偏移量: int) -> bool`

将鼠标移动到当前鼠标位置的偏移处

#### 浏览器元素操作.鼠标移到元素中间

`鼠标移到元素中间(self) -> bool`

将鼠标移到元素的中间

#### 浏览器元素操作.鼠标移动

`鼠标移动(self, X偏移量: int, Y偏移量: int) -> bool`

将鼠标移动指定元素的偏移量

#### 浏览器元素操作.鼠标抬起

`鼠标抬起(self) -> bool`

释放元素上按住的鼠标键

#### 浏览器元素操作.按下全选

`按下全选(self) -> bool`

发送 Ctrl+A。

#### 浏览器元素操作.按下复制

`按下复制(self) -> bool`

发送 Ctrl+C。

#### 浏览器元素操作.按下剪切

`按下剪切(self) -> bool`

发送 Ctrl+X。

#### 浏览器元素操作.按下粘贴

`按下粘贴(self) -> bool`

发送 Ctrl+V。

#### 浏览器元素操作.下拉框选择值

`下拉框选择值(self, value: str) -> bool`

select标签的value属性的值

#### 浏览器元素操作.下拉框选择索引

`下拉框选择索引(self, id: str | int) -> bool`

下拉框的索引

#### 浏览器元素操作.下拉框选择文本

`下拉框选择文本(self, text: str) -> bool`

下拉框的文本值

#### 浏览器元素操作.下拉框全部取消选中

`下拉框全部取消选中(self) -> bool`

清空多选下拉框的选择。

#### 浏览器元素操作.下拉框取消选中索引

`下拉框取消选中索引(self, id: str | int) -> bool`

按从零开始的索引取消选择。

#### 浏览器元素操作.下拉框取消选中值

`下拉框取消选中值(self, value: str) -> bool`

按选项值取消选择。

#### 浏览器元素操作.下拉框取消选中文本

`下拉框取消选中文本(self, text: str) -> bool`

按可见文本取消选择。

#### 浏览器元素操作.下拉框取全部选中项

`下拉框取全部选中项(self) -> list[WebElement]`

返回属于此选择标记的所有选择的选项的列表

#### 浏览器元素操作.下拉框取选中项

`下拉框取选中项(self) -> WebElement`

该选择标记中的第一个选择的选项（或正常选择中的当前选择的选项）

#### 浏览器元素操作.下拉框取列表项

`下拉框取列表项(self) -> list[WebElement]`

返回属于该选择标签的所有选项的列表

#### 浏览器元素操作.取矩形

`取矩形(self) -> dict`

读取元素位置和大小。

#### 浏览器元素操作.截图保存

`截图保存(self, 文件名: str) -> bool`

将当前元素的屏幕快照保存到PNG图像文件中

#### 浏览器元素操作.截图base64

`截图base64(self) -> str`

以base64编码字符串的形式获取当前元素的屏幕快照

#### 浏览器元素操作.截图png

`截图png(self) -> bytes`

以二进制数据获取当前元素的屏幕截图
