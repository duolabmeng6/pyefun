# 示例代码

使用 Python 3.11 或更高版本。在仓库根目录安装开发依赖后，可先运行这三个离线示例。

```bash
uv sync --locked
uv run --locked python 示例代码/测试读取ini文件.py
uv run --locked python 示例代码/python定时器.py
uv run --locked python 示例代码/线程池进程池协程池例子/协程池测试.py
```

第一项会显示 INI 和 JSON 往返结果均为 True。第二项演示定时任务与取消。第三项分别以两种方式投递任务，每轮应完成 9 项，回调次序可以不同。示例可以独立导入，启动任务的代码放在程序入口。

## 按用途选择

|主题|示例|需要准备的内容|
|---|---|---|
|基础用法|[属性和描述符](python_class_test.py)、[嵌套字典](测试灵活变量.py)、[中文错误提示](测试中文错误提示.py)|错误提示示例会主动触发四种异常。|
|时间和配置|[周期任务](python定时器.py)、[INI 与 JSON](测试读取ini文件.py)、[环境变量](python读取env文件.py)|.env 文本解析需要 config 扩展。示例只使用内存数据，并在结束时恢复进程环境。|
|并发|[线程池、进程池和协程池](线程池进程池协程池例子/)|带 Gevent 的两个示例需要 tools 扩展。进程池请以脚本形式运行，保留主程序入口。|
|表格|[XLSX](excel/excel_openpyxl_使用例子.py)、[XLS](excel/excel_xlwr使用例子.py)|需要 excel 扩展。XLSX 从文件插入项目截图，行列从 1 开始。XLS 从内存插入 BMP 色块，行列从 0 开始。两例在临时目录生成工作簿，结束后自动清理。|
|数据分析|[pandas](pandas/pandas操作.py)|另装 pandas 和 openpyxl。使用本目录内两份 stock_data 样本，分别输出行列数。|
|JavaScript|[加法示例](python执行js.py)|需要 PyExecJS 和本机 Node.js。示例只执行内置的加法函数。|
|模拟请求|[百度翻译](HTTP请求类例子/百度翻译/main.py)、[图片编码](testocr.py)、[代理参数](某讯动态代理参数获取.py)|请先阅读下方的服务说明。|

在已有 Python 环境中可按需安装本地项目的扩展。例如 `python -m pip install -e '.[config,excel]'`。

## 服务与浏览器

- 翻译脚本在命令行使用模拟响应。显式调用其中的 `百度翻译` 会向百度官方服务发送文本，可能计费，需要由环境提供 `BAIDU_APP_ID` 和 `BAIDU_SECRET_KEY`。同目录的历史 JavaScript 文件保留作资料，新示例不执行它。
- OCR 示例只把 test.png 编码到内存。显式调用 `ocr` 才会上传图片，请先确认目标服务可信、接口路径正确且图片允许上传。
- 代理脚本仅提示配置项名称。生成参数需要 `PROXY_URL`、`PROXY_ORDER_NO` 和 `PROXY_SECRET`。认证信息和生成结果都应保密。
- [浏览器操作](浏览器操作/)可按[单项安装说明](../docs/使用教程/扩展.md#按用途安装)安装 Selenium。本机还需要 Chrome 和匹配的 chromedriver。搜索交互和浏览器特征演示默认从 PATH 查找驱动，也可用 `CHROME_BINARY` 和 `CHROMEDRIVER` 指定浏览器与驱动。旧的“浏览器隐藏特征”文件保留原名，当前只演示读取本地页面特征和源码。函数计算入口从 `CHROME_BINARY` 与 `CHROMEDRIVER` 取得可执行文件路径。历史 HTML 和 Compose 文件不参与运行。

请保留同目录的 `_本地页面.py`。三个示例只在 `127.0.0.1` 上临时提供一张测试页，需要允许本机回环访问。结束后自动释放端口。运行 `python 示例代码/浏览器操作/浏览器自动化测试.py` 应看到标题“本地搜索”和结果 `pyefun`，特征示例应打印浏览器语言与源码长度，函数计算入口应返回 `PyEfun`。

## wx 历史示例

[wxefun](wxefun/) 与 [wxpython](wxpython/) 共保留 14 个桌面程序，以及原来的界面定义和图片。窗口类依赖已迁出的 [wxefun 独立项目](https://github.com/duolabmeng6/wxefun)、匹配的 wxPython 版本和图形桌面。PyEfun 2.0 安装包不包含这些组件。独立项目[此版本](https://github.com/duolabmeng6/wxefun/tree/1977cfb1584a9254efed6e2d6d33fc972887ee73)需要将包含 `wxefun` 的目录加入 Python 搜索路径。使用 `import wxefun as wx`，旧路径仅供该项目取回已加载的事件定义。Debian 13 上还需 `python3-wxgtk4.0` 和 `python3-wxgtk-webview4.0`，可先运行 `python -c "import wx.html2, wxefun"` 核对环境。

运行[组件属性示例](wxefun/测试wx模块ui_易语言组件属性测试.py)，点击“测试_列表框”应显示 100 项，选择一项会打印事件，两秒后自动清空。点击“测试进度条”应走到 100，点击“测试图片加载”会在两张图片间切换。也可执行 `python tests/集成/check_wx.py`，直接向本进程窗口发送按钮和计时事件。

[综合控件](wxpython/12.py)保留 26 个控件，按用途分三栏。输入文字后点“显示输入内容”，拖动滑块调整进度，缩放窗口时日历和网页应完整可见。[超级列表](wxefun/测试wx超级列表.py)也会跟着窗口伸缩。

[代码自动生成测试](wxpython/代码自动生成测试.py) 可单独离线运行。它从示例类的语法树生成方法模板，无需运行待分析的源码。仅显式传入 `复制到剪贴板=True` 时调用剪贴板工具。

[查看本轮验证范围](../docs/开发日志/示例.md)
