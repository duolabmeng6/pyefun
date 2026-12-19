# PyEfun 易函数

[![Python 检查](https://github.com/duolabmeng6/pyefun/actions/workflows/python-app.yml/badge.svg)](https://github.com/duolabmeng6/pyefun/actions/workflows/python-app.yml)
[![PyPI](https://img.shields.io/pypi/v/pyefun.svg)](https://pypi.org/project/pyefun/)

用熟悉的中文命令写 Python。PyEfun 提供文本、日期、文件、网络、数据和并发工具，保留易语言和精易模块用户熟悉的名称。2.0 要求 Python 3.11 或更新版本。

[中文函数手册](https://github.com/duolabmeng6/pyefun/blob/master/docs/函数手册/函数总索引.md) · [使用教程](https://github.com/duolabmeng6/pyefun/blob/master/docs/文档导航.md) · [示例代码](https://github.com/duolabmeng6/pyefun/tree/master/示例代码) · [从 1.x 迁移](https://github.com/duolabmeng6/pyefun/blob/master/docs/升级历史/第二代.md)

## 五分钟上手

**当前 master 是 2.0.0rc1 候选版。** 本次没有发布到 PyPI。进入本仓库的干净虚拟环境安装，或指定 Git 提交安装，便于复现结果。

```bash
python -m pip install .
```

日期计算和中英文格式化默认使用 Python 标准库。需要继续使用 Pendulum 对象或其他语言时，运行 `python -m pip install ".[time]"`。详见[时间兼容说明](docs/使用教程/快速开始.md)。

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

运行 `help(ef.写到文件)` 可查看中文说明。SQLite 使用标准库，Excel 等扩展另装，例如 `python -m pip install ".[excel]"`。详见[扩展安装与验证范围](https://github.com/duolabmeng6/pyefun/blob/master/docs/使用教程/扩展.md)。

## 升级提醒

**先检查旧代码中的 eRequests.delete 调用。** 旧实现误发 GET，2.0 会真实发送 DELETE，可能删除服务器上的资源。升级前请在隔离环境验证业务脚本，仍使用 1.x 的项目可固定 `pyefun==1.3.13`。

## 参与维护

完整检出后执行 `uv sync --locked` 与 `uv run --locked python -m pytest`。测试和示例使用临时文件、模拟服务或回环 HTTP。真实账户、浏览器、模型和平台能力需要另外验证。

[贡献说明](https://github.com/duolabmeng6/pyefun/blob/master/CONTRIBUTING.md) · [更新记录](https://github.com/duolabmeng6/pyefun/blob/master/CHANGELOG.md) · [GoEfun](https://github.com/duolabmeng6/goefun) · [Qt 中文组件](https://github.com/duolabmeng6/qtefun)

采用 Apache License 2.0。
