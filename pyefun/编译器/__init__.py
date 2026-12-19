"""可信 Python 脚本的本地编译工具，外部程序须另行准备。"""

from . import 编译器 as _实现
from .编译器 import (
    设置系统PATH环境变量,
    cmd回显模式,
    停止运行,
    初始化编译环境,
    取gcc版本,
    取nuitka版本,
    取pythonSitePackages目录,
    取python执行路径,
    取python版本,
    定位模块所在路径,
    日志,
    日志类,
    显示控制台窗口,
    结束进程和子进程,
    编译_nuitka,
    编译_pyinstaller,
    编译器配置,
    编译器配置类,
    编译文件,
    自动处理依赖缺失问题,
    解压7z,
    运行命令,
    运行设计好的文件,
    隐藏控制台窗口,
)

pid: int | None
上一次依赖: str

__all__ = [
    "cmd回显模式",
    "pid",
    "上一次依赖",
    "停止运行",
    "初始化编译环境",
    "取gcc版本",
    "取nuitka版本",
    "取pythonSitePackages目录",
    "取python执行路径",
    "取python版本",
    "定位模块所在路径",
    "日志",
    "日志类",
    "显示控制台窗口",
    "结束进程和子进程",
    "编译_nuitka",
    "编译_pyinstaller",
    "编译器配置",
    "编译器配置类",
    "编译文件",
    "自动处理依赖缺失问题",
    "解压7z",
    "设置系统PATH环境变量",
    "运行命令",
    "运行设计好的文件",
    "隐藏控制台窗口",
]


def __getattr__(名称: str) -> object:
    """读取最近一次任务状态，避免包导入时复制过期的进程号。"""
    if 名称 in {"pid", "上一次依赖"}:
        return getattr(_实现, 名称)
    raise AttributeError(名称)
