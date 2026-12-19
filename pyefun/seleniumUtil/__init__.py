"""兼容旧版 Selenium 浏览器及键盘常量导入。"""

try:
    from .seleniumUtil import *  # noqa: F403
except ModuleNotFoundError as 错误:
    if 错误.name != "selenium":
        raise
    raise ModuleNotFoundError(
        "浏览器操作需要 Selenium 4，请安装 pyefun[automation]。", name="selenium"
    ) from 错误
