"""跨平台系统信息、控制台编码、延时与命令执行。"""

from __future__ import annotations

import platform
import subprocess
import sys
import time
from collections.abc import Sequence

__all__ = [
    "控制台_设置编码为UTF8",
    "延时",
    "控制台_取当前编码为",
    "是否为PyInstaller编译后环境",
    "系统_是否为linux系统",
    "系统_是否为mac系统",
    "系统_是否为window系统",
    "运行",
]


def 控制台_设置编码为UTF8() -> None:
    """原地调整标准输出和错误流的编码，跳过不支持重配置的重定向流。"""
    for 输出流 in (sys.stdout, sys.stderr):
        重配置 = getattr(输出流, "reconfigure", None)
        if callable(重配置):
            重配置(encoding="utf-8", line_buffering=True)


def 控制台_取当前编码为() -> str | None:
    """返回标准输出的编码。没有控制台或输出流未声明编码时返回 None。"""
    return getattr(sys.stdout, "encoding", None)


def 系统_是否为window系统() -> bool:
    """判断当前操作系统是否为 Windows。"""
    return platform.system().lower() == "windows"


def 系统_是否为linux系统() -> bool:
    """判断当前操作系统是否为 Linux。"""
    return platform.system().lower() == "linux"


def 系统_是否为mac系统() -> bool:
    """判断当前操作系统是否为 macOS。"""
    return platform.system().lower() == "darwin"


def 延时(秒: float) -> None:
    """暂停当前线程。受系统调度影响，实际等待时间可能更长。

    Args:
        秒: 等待时长，单位为秒。例如 5 毫秒应传入 `0.005`。

    Raises:
        ValueError: 等待时间为负数。
    """
    time.sleep(秒)


def 运行(cmd: str | Sequence[str]) -> str:
    """运行命令并等待结束，标准错误沿用父进程的错误流。

    Args:
        cmd: 参数列表直接调用程序。为兼容旧脚本，字符串交给系统 Shell 解释，只能传可信命令。

    Returns:
        标准输出文本，包含末尾换行。命令退出码非零时仍返回输出。

    Raises:
        OSError: 无法启动进程。

    Examples:
        >>> from pyefun.系统 import 运行
        >>> import sys
        >>> 运行([sys.executable, "-c", "print(42)"]).strip()
        '42'
    """
    结果 = subprocess.run(
        cmd, shell=isinstance(cmd, str), stdout=subprocess.PIPE, text=True, check=False
    )
    return 结果.stdout


def 是否为PyInstaller编译后环境() -> bool:
    """检查 PyInstaller 在单文件或目录模式下设置的 sys._MEIPASS 标记。"""
    return hasattr(sys, "_MEIPASS")
