# PyEfun 易函数

[![Python 检查](https://github.com/duolabmeng6/pyefun/actions/workflows/python-app.yml/badge.svg)](https://github.com/duolabmeng6/pyefun/actions/workflows/python-app.yml)
[![PyPI](https://img.shields.io/pypi/v/pyefun.svg)](https://pypi.org/project/pyefun/)

用熟悉的中文命令写 Python。PyEfun 提供文本、日期、文件、网络、数据和并发工具，保留易语言和精易模块用户熟悉的名称。2.0 要求 Python 3.11 或更新版本。

[最新中文函数手册](https://github.com/duolabmeng6/pyefun/blob/master/docs/函数手册/函数总索引.md) · [使用教程](https://github.com/duolabmeng6/pyefun/blob/master/docs/文档导航.md) · [示例代码](https://github.com/duolabmeng6/pyefun/tree/master/示例代码) · [升级指南](https://github.com/duolabmeng6/pyefun/blob/master/docs/升级历史/第二代.md)

|安装来源|对应文档|
|---|---|
|[PyPI 正式版 2.0.0](https://pypi.org/project/pyefun/2.0.0/)|[随版本存档的函数手册](https://github.com/duolabmeng6/pyefun/blob/2.0.0/docs/函数手册/函数总索引.md)|
|master 开发版 2.0.1.dev0|[新增功能、修复与兼容性变化](https://github.com/duolabmeng6/pyefun/blob/master/CHANGELOG.md)|

**使用 2.0.0 覆盖文件前请先备份。** 保存失败或下载中断可能损坏旧文件。建议先写到新路径，读回核对后再替换。加载 INI 报错后，请用新对象重读原文件再修改。

## 从 1.x 升级前

**请先核查所有 `eRequests.delete()` 调用。** 旧版实际发送 GET。2.0 会发送 DELETE，可能删除服务器资源。如果原意是读取内容，请改用 `get()`。先在隔离环境验证业务脚本，暂缓升级可固定 `pyefun==1.3.13`。

## 五分钟上手

在新的 Python 3.11 或更高版本虚拟环境中，从 PyPI 安装 2.0 并检查版本。

```bash
python -m pip install "pyefun==2.0.0"
python -c "import pyefun; print(pyefun.__version__)"
```

也可在仓库根目录执行 `python -m pip install .` 安装当前源码。**日期计算、时间戳、区间遍历和中英文格式化都无需安装 Pendulum。** 旧项目依赖 Pendulum 3 的类型或其他语言时，参见[兼容选项](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/快速开始.md#继续使用-pendulum)。

从一条取件短信中提取门店和取件码，保留前导零。

```python
import pyefun as ef

短信 = "【青禾书店】您的取件码为 0386，请于今日领取。"
门店 = ef.文本_取出中间文本(短信, "【", "】")
取件码 = ef.文本_取出中间文本(短信, "取件码为 ", "，")
print(f"{门店} · 取件码 {取件码}")
assert (门店, 取件码) == ("青禾书店", "0386")
```

输出为 `青禾书店 · 取件码 0386`。还可以使用熟悉的星号导入，或只导入需要的函数。

```python
from pyefun import *

assert 取文本左边("春夏秋冬", 2) == "春夏"

from pyefun.文本 import 文本_取左边

assert 文本_取左边("春夏秋冬", "秋") == "春夏"
```

## 按任务查找

|想做什么|入口|例子|
|---|---|---|
|整数、数组与字典|pyefun.基础|取整、数组、字典_取指定键值|
|截取、匹配、编解码|pyefun.文本|取文本中间、寻找文本、编码_URL编码|
|文件与目录|pyefun.文件|写到文件、文件_写出、读入文本|
|时间与计时|pyefun.时间|创建日期时间、时间统计|
|JSON 与配置|pyefun.数据处理|json到文本、配置项|
|系统与控制台|pyefun.系统|读环境变量、运行|
|HTTP 请求|pyefun.网络|eRequests|
|并发处理|pyefun.并发|线程池、进程池|

运行 `help(ef.写到文件)` 可查看中文说明。SQLite 使用标准库，Excel 等扩展另装，例如 `python -m pip install "pyefun[excel]"`。详见[扩展安装与验证范围](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/扩展.md)。

## 试用开发版

以下新功能在 master 开发版提供。PyPI 的 2.0.0 仍使用上方的存档手册。在仓库根目录安装所需功能即可。可以组合选装，例如 `python -m pip install ".[asr,video,s3]"`。

|任务|导入入口|安装和使用条件|
|---|---|---|
|[本地文件、多个盘和 efcFile 迁移](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/文件存储.md)|`pyefun.文件存储` 或 `from pyefun import efcFile`|`python -m pip install .`。云存储按需选装 OSS 的 `cloud`、S3 的 `s3` 或七牛的 `qiniu`|
|[音视频转码、截图、缩放和时长](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/音视频处理.md)|`pyefun.ffmpeg`|基础安装加系统 FFmpeg，也可选装 `video` 提供备用程序。读取信息和时长需要系统 ffprobe|
|[离线转文字和带时间轴的字幕](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/语音处理.md#第一次使用)|`pyefun.人工智能`|选装 `asr`，首次使用自动下载所选模型。可[按方言、内存和磁盘选模型](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/语音处理.md#选择离线模型)。已有时间轴时基础包即可导出 SRT、WebVTT|
|[文字转语音和多音色管理](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/语音处理.md#文字转语音)|`pyefun.人工智能`|选装 `tts`，准备厂商凭据。在线合成可能收费|

想把几项功能连起来用，可以从[下载录音、离线识别并归档字幕](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/语音处理.md#从录音盘取文件并归档字幕)开始。

## 参与维护

完整检出后执行 `uv sync --locked` 与 `uv run --locked python -m pytest`。默认测试使用临时文件、模拟服务或回环 HTTP。另有独立的[安装包与集成检查](https://github.com/duolabmeng6/pyefun/blob/master/docs/开发规范/版本发布.md)，使用临时数据库、本地网页和离线模型。外部账号服务未做线上联调。

[贡献说明](https://github.com/duolabmeng6/pyefun/blob/master/CONTRIBUTING.md) · [更新记录](https://github.com/duolabmeng6/pyefun/blob/master/CHANGELOG.md) · [GoEfun](https://github.com/duolabmeng6/goefun) · [Qt 中文组件](https://github.com/duolabmeng6/qtefun)

采用 Apache License 2.0。
