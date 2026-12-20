"""访问当前进程的环境变量，解析 .env 文本时按需导入 python-dotenv。"""

from __future__ import annotations

import os
from collections.abc import MutableMapping
from io import StringIO
from types import ModuleType

__all__ = [
    "取环境变量",
    "取系统所有环境变量",
    "环境变量_从文本中加载至系统",
    "环境变量_从文本中解析",
    "环境变量_获取",
    "环境变量_设置",
    "置环境变量",
]


def _加载dotenv() -> ModuleType:
    try:
        import dotenv
    except ModuleNotFoundError as error:
        if error.name != "dotenv":
            raise
        raise ModuleNotFoundError(
            "解析 .env 文本需要 python-dotenv，请执行 pip install 'pyefun[config]'",
            name="dotenv",
        ) from error
    return dotenv


def 环境变量_从文本中解析(env文件数据: str) -> dict[str, str | None]:
    """解析 .env 文本为字典，支持变量插值。没有赋值的键对应 None，不改变进程环境。

    Args:
        env文件数据: 直接传入文件内容，例如 `MODE=test`。多项之间用换行分隔。

    Raises:
        ModuleNotFoundError: 解析文本需要先安装 `pyefun[config]`。

    Examples:
        # 本例使用 python-dotenv，可通过 pyefun[config] 安装。
        from pyefun.数据处理 import 环境变量_从文本中解析

        配置 = 环境变量_从文本中解析("MODE=test\\nEMPTY=\\nUNSET")
        assert 配置 == {"MODE": "test", "EMPTY": "", "UNSET": None}
    """
    dotenv = _加载dotenv()
    with StringIO(env文件数据) as 输入:
        return dotenv.dotenv_values(stream=输入)


def 环境变量_从文本中加载至系统(env文件数据: str, 覆盖: bool = True) -> bool:
    """将 .env 文本载入当前进程。

    Args:
        env文件数据: .env 文件的文本内容。
        覆盖: 是否覆盖已有变量，默认为真。

    Returns:
        python-dotenv 的加载结果，不能据此判断某个已有变量是否发生变化。
    """
    dotenv = _加载dotenv()
    with StringIO(env文件数据) as 输入:
        return dotenv.load_dotenv(stream=输入, override=覆盖)


def 取系统所有环境变量() -> MutableMapping[str, str]:
    """返回当前进程的 os.environ，修改此映射会同步改变进程环境。"""
    return os.environ


def 取环境变量(环境变量名称: str) -> str | None:
    """读取环境变量，不存在时返回 None。

    Args:
        环境变量名称: 要查找的变量名，例如 `PATH`。
    """
    return os.environ.get(环境变量名称)


def 置环境变量(环境变量名称: str, 欲写入内容: str) -> str:
    """仅在变量不存在时写入内容，返回写入后实际生效的字符串。

    Args:
        环境变量名称: 当前进程中的变量名。
        欲写入内容: 仅在该变量尚未设置时使用的文本，已有值即使为空也会保留。
    """
    return os.environ.setdefault(环境变量名称, 欲写入内容)


def 环境变量_获取(环境变量名称: str) -> str | None:
    """取环境变量的别名，不存在时返回 None。

    Args:
        环境变量名称: 要查找的变量名，例如 `PATH`。
    """
    return 取环境变量(环境变量名称)


def 环境变量_设置(环境变量名称: str, 欲写入内容: str) -> str:
    """置环境变量的别名，保留已存在的变量。

    Args:
        环境变量名称: 当前进程中的变量名。
        欲写入内容: 仅在该变量尚未设置时使用的文本，已有值即使为空也会保留。
    """
    return 置环境变量(环境变量名称, 欲写入内容)
