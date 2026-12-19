"""标识符、环境变量、控制台和表达式执行工具。"""

import hashlib
import os
import random
import secrets
import socket
import string
import sys
import uuid
from collections.abc import MutableMapping
from typing import Any, NoReturn


def 取uuid() -> str:
    """生成含连字符的随机 UUID 文本。"""
    return str(uuid.uuid4())


def 取短id() -> str:
    """随机生成 8 位大小写英文字母和数字组合，结果可能重复。"""
    return "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))


def 取md5(内容: str, 编码: str = "utf-8") -> str:
    """按指定编码计算文本的 MD5 校验值。仅用于兼容旧数据格式。"""
    return 取数据md5(内容.encode(编码))


def 取数据md5(内容: bytes | bytearray | memoryview) -> str:
    """返回二进制数据的 32 位十六进制 MD5 校验值。"""
    return hashlib.md5(内容, usedforsecurity=False).hexdigest()


def 数组_随机排序(items: list) -> None:
    """原地随机打乱列表中的成员。"""
    random.shuffle(items)


def 取执行文件名() -> str:
    """返回启动脚本名，交互式运行时可能为空或为特殊标记。"""
    return os.path.basename(sys.argv[0]) if sys.argv else ""


def 读环境变量(环境变量名称: str) -> str | None:
    """返回当前进程中的环境变量值，未设置时返回 None。"""
    return os.environ.get(环境变量名称)


def 写环境变量(环境变量名称: str, 欲写入内容: str) -> str:
    """仅在当前进程中尚未设置时写入，返回写入后或原有的字符串值。"""
    return os.environ.setdefault(环境变量名称, 欲写入内容)


def 取主机名() -> str:
    """返回本机主机名。"""
    return socket.gethostname()


def 转换为IP地址(欲转换主机名: str) -> str:
    """将主机名解析为 IPv4 地址，解析失败时引发 socket.gaierror。"""
    return socket.gethostbyname(欲转换主机名)


def 标准输入() -> str:
    """读取标准输入的一行并去掉末尾换行，到达文件末尾时引发 EOFError。"""
    return input()


def 标准输出(*args: object) -> None:
    """将各参数以空格分隔，输出到标准输出并换行。"""
    print(*args)


def 结束(*args: str | int | None, **kwargs: Any) -> NoReturn:
    """引发 SystemExit。可传一个退出码，省略时正常退出。"""
    sys.exit(*args, **kwargs)


def 运行python代码(
    代码: str,
    全局变量: dict[str, Any] | None = None,
    局部变量: MutableMapping[str, Any] | None = None,
) -> Any:
    """用 eval 计算受信任的表达式并返回结果。不得传入未经审核的外部输入。"""
    return eval(代码, 全局变量, 局部变量)


def 执行python代码(
    代码: str,
    全局变量: dict[str, Any] | None = None,
    局部变量: MutableMapping[str, Any] | None = None,
) -> None:
    """用 exec 执行受信任的语句，结果可从传入的命名空间读取。不得执行外部输入。"""
    exec(代码, 全局变量, 局部变量)


def 取桌面目录() -> str:
    """返回用户主目录下的 Desktop 路径，不检查目录是否存在。"""
    return os.path.join(os.path.expanduser("~"), "Desktop")


def 进度条(分子: int, 分母: int) -> None:
    """显示当前项完成后的进度。分子是从 0 开始的项索引，分母是总数。"""
    if 分母 <= 0 or not 0 <= 分子 < 分母:
        raise ValueError("总数须大于 0，索引应在 0 到总数减一之间")
    百分比 = (分子 + 1) / 分母 * 100
    进度 = ">" * int(百分比)
    print(f"\r[{进度:<100}]{百分比:g}%", end="\n" if 分子 + 1 == 分母 else "")


def 单行覆盖输出(*args: object) -> None:
    """回到行首并输出各参数，不追加换行。"""
    print("\r", *args, end="")
