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
    """按指定编码计算文本的 MD5 校验值。仅用于兼容旧数据格式。

    Args:
        内容: 要计算校验值的原始文本，包括空格和换行。
        编码: 用于把文本转成字节的字符集，需要与被校验数据的编码一致。

    Returns:
        32 个小写十六进制字符。

    Raises:
        LookupError: 字符集名称无法识别。
        UnicodeEncodeError: 指定编码无法表示文本中的某些字符。
    """
    return 取数据md5(内容.encode(编码))


def 取数据md5(内容: bytes | bytearray | memoryview) -> str:
    """返回二进制数据的 32 位十六进制 MD5 校验值。

    Args:
        内容: 要校验的原始字节，过程中不转换字符编码。
    """
    return hashlib.md5(内容, usedforsecurity=False).hexdigest()


def 数组_随机排序(items: list) -> None:
    """原地随机打乱列表中的成员。

    Args:
        items: 待打乱的可变列表。要保留原顺序，请传入列表副本。
    """
    random.shuffle(items)


def 取执行文件名() -> str:
    """返回启动脚本名，交互式运行时可能为空或为特殊标记。"""
    return os.path.basename(sys.argv[0]) if sys.argv else ""


def 读环境变量(环境变量名称: str) -> str | None:
    """返回当前进程中的环境变量值，未设置时返回 None。

    Args:
        环境变量名称: 当前进程中要查询的变量名，不加 Shell 的变量引用符号。
    """
    return os.environ.get(环境变量名称)


def 写环境变量(环境变量名称: str, 欲写入内容: str) -> str:
    """仅在当前进程中尚未设置时写入，返回写入后或原有的字符串值。

    Args:
        环境变量名称: 要在当前进程中设置的变量名。
        欲写入内容: 仅当该变量不存在时写入的字符串。已有值即使为空也会保留。
    """
    return os.environ.setdefault(环境变量名称, 欲写入内容)


def 取主机名() -> str:
    """返回本机主机名。"""
    return socket.gethostname()


def 转换为IP地址(欲转换主机名: str) -> str:
    """通过系统名称解析服务获取主机的 IPv4 地址。

    Args:
        欲转换主机名: 待解析的主机名，不含协议、端口和路径。

    Raises:
        gaierror: 无法解析主机，可用 `socket.gaierror` 捕获。
    """
    return socket.gethostbyname(欲转换主机名)


def 标准输入() -> str:
    """读取标准输入的一行并去掉末尾换行，到达文件末尾时引发 EOFError。"""
    return input()


def 标准输出(*args: object) -> None:
    """将各参数以空格分隔，输出到标准输出并换行。

    Args:
        args: 依次输出的对象。省略全部参数时仅输出换行。
    """
    print(*args)


def 结束(*args: str | int | None, **kwargs: Any) -> NoReturn:
    """请求退出当前线程。在主线程中，未捕获的退出异常会让解释器开始退出。

    Args:
        args: 最多传一个位置参数。0 或 None 表示正常退出，非零整数表示错误，也可传错误消息。
        kwargs: 保留历史签名。底层 `sys.exit` 不接受关键字参数，请省略。

    Raises:
        SystemExit: 参数合法时引发，可在退出前执行 finally 中的清理。
        TypeError: 传入多个位置参数或使用关键字参数。
    """
    sys.exit(*args, **kwargs)


def 运行python代码(
    代码: str,
    全局变量: dict[str, Any] | None = None,
    局部变量: MutableMapping[str, Any] | None = None,
) -> Any:
    """用 eval 计算受信任的表达式并返回结果。不得传入未经审核的外部输入。

    Args:
        代码: 可求值的 Python 表达式文本，只接受已审核的内容。
        全局变量: 表达式使用的全局字典。Python 可能自动补入 `__builtins__`。
        局部变量: 优先查找变量的局部映射。只传全局字典时，与全局变量共用同一字典。
    """
    return eval(代码, 全局变量, 局部变量)


def 执行python代码(
    代码: str,
    全局变量: dict[str, Any] | None = None,
    局部变量: MutableMapping[str, Any] | None = None,
) -> None:
    """用 exec 执行受信任的语句，结果可从传入的命名空间读取。不得执行外部输入。

    Args:
        代码: 一条或多条受信任的 Python 语句。
        全局变量: 执行使用的全局字典。只提供此字典时，赋值结果也保存在这里。
        局部变量: 存放局部变量的可变映射，执行后可从中读取赋值结果。
    """
    exec(代码, 全局变量, 局部变量)


def 取桌面目录() -> str:
    """返回用户主目录下的 Desktop 路径，不检查目录是否存在。"""
    return os.path.join(os.path.expanduser("~"), "Desktop")


def 进度条(分子: int, 分母: int) -> None:
    """在终端原地显示当前项完成后的百分比。

    Args:
        分子: 当前项从 0 开始的下标。第一项完成时传 0。
        分母: 总项数。处理最后一项时会输出换行。

    Raises:
        ValueError: 总项数小于等于 0，或下标超出范围。
    """
    if 分母 <= 0 or not 0 <= 分子 < 分母:
        raise ValueError("总数须大于 0，索引应在 0 到总数减一之间")
    百分比 = (分子 + 1) / 分母 * 100
    进度 = ">" * int(百分比)
    print(f"\r[{进度:<100}]{百分比:g}%", end="\n" if 分子 + 1 == 分母 else "")


def 单行覆盖输出(*args: object) -> None:
    """回到行首并输出各参数，不追加换行。

    Args:
        args: 希望显示在当前行的对象，多个对象以空格分隔。内容比上次短时可能残留旧字符。
    """
    print("\r", *args, end="")
