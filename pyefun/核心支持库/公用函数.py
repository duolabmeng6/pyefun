"""中文异常提示、兼容布尔返回值的装饰器和按需导入工具。"""

from __future__ import annotations

import re
import traceback
from collections.abc import Callable, Sequence
from datetime import datetime
from functools import wraps
from importlib import import_module
from types import ModuleType
from typing import Literal, ParamSpec, TypeVar

__all__ = [
    "参考_enter",
    "层信息",
    "异常处理返回类型逻辑型",
    "异常显示信息",
    "报错_列表索引",
    "报错_层级",
    "报错_按索引取项",
    "报错_无属性",
    "报错_递归",
    "报错_除零",
    "报错信息",
    "提取",
    "提示",
    "类型中文化",
    "设置_异常处理_显示信息",
]

_参数 = ParamSpec("_参数")
_返回 = TypeVar("_返回")

异常显示信息 = 2
报错_列表索引 = "取列表内容时，索引超出范围"
报错_层级 = "调用层级如下"
报错_除零 = "请勿除以零"
报错_递归 = "递归过深。请确认: 1、的确需要递归 2、递归的收敛正确"
报错_按索引取项 = "不支持按索引取项"
报错_无属性 = "没有属性"
参考_enter = "\n参考：https://stackoverflow.com/questions/1984325/explaining-pythons-enter-and-exit"


def 设置_异常处理_显示信息(显示信息: int = 2) -> None:
    """调整当前进程内布尔返回值装饰器的异常提示级别。

    Args:
        显示信息: 0 静默，1 只显示函数名和时间，2 追加异常提示和回溯。
    """
    global 异常显示信息
    异常显示信息 = 显示信息


class 层信息:
    """保存回溯中一层的行号、源码和文件名。"""

    def __init__(self, 行号: int | None, 内容: str | None, 文件名: str) -> None:
        """记录一次调用对应的源码位置。

        Args:
            行号: 源码中的行号，从 1 开始，未知时可传 None。
            内容: 该行的源码文本，无法读取时可传 None。
            文件名: 回溯中记录的源码路径或文件标识。
        """
        self.行号 = 行号
        self.内容 = 内容
        self.文件名 = 文件名


def 提取(各层: Sequence[traceback.FrameSummary]) -> list[层信息]:
    """将 traceback.extract_tb 的结果按从异常发生处到最外层的顺序排列。

    Args:
        各层: 由 `traceback.extract_tb` 得到的帧摘要序列，传入时保持原顺序。
    """
    return [层信息(层.lineno, 层.line, 层.filename) for 层 in reversed(各层)]


def 报错信息(例外: Exception) -> list[str]:
    """根据传入的异常生成提示和回溯。未抛出过的异常只返回提示。

    Args:
        例外: 通常传入 `except` 捕获的异常实例，无需单独传入回溯。

    Returns:
        首行是异常提示，后续按异常发生处到外层调用的顺序列出源码位置。

    Examples:
        from pyefun.系统 import 报错信息

        try:
            单价 = 100 / 0
        except ZeroDivisionError as 错误:
            说明 = 报错信息(错误)
            assert 说明[0] == "请勿除以零"
    """
    各行 = [提示(type(例外).__name__, str(例外))]
    行信息 = 提取(traceback.extract_tb(例外.__traceback__))
    for 层号, 行 in enumerate(行信息, start=1):
        if 层号 == 2:
            各行.append(报错_层级)
        各行.append(f'见 File "{行.文件名}", line {行.行号}：{行.内容}')
    return 各行


# 同行任一单引号能匹配时，首个单引号也能匹配，贪婪分组会吸收中间的引号。
# 每行只从首个引号尝试一次，避免缺少后缀时从每个引号重复扫描整行。
_取项字样 = "' object is not subscriptable"
_属性字样 = "' object has no attribute '"
_缺参字样 = " missing 1 required positional argument: '"
_不可取项 = re.compile(r"(?m)^[^'\n]*+'(.*)" + _取项字样)
_缺少属性 = re.compile(r"(?m)^[^'\n]*+'(.*)" + _属性字样 + "(.*)'")
_参数缺失 = re.compile("(.*)" + _缺参字样 + "(.*)'")
_拼接类型错误 = re.compile(r'can only concatenate str \(not "(.*)"\) to str')


def _含异常字样(原信息: str, 字样: str) -> bool:
    # 长消息的类型说明常在末尾。末尾没找到时再从头查，避免倒扫整段附加信息。
    if type(原信息) is not str or (len(原信息) > 256 and 原信息.find(字样, -128) != -1):
        return True
    return 字样 in 原信息


def 提示(类型: str, 原信息: str) -> str:
    """翻译常见 Python 异常，未收录的异常类型会连同原始消息一并返回。

    Args:
        类型: 异常类的名称，例如 `KeyError`，可用 `type(错误).__name__` 取得。
        原信息: 异常的原始消息，通常为 `str(错误)`。
    """
    if 类型 == "NameError":
        return re.sub(r"name '(.*)' is not defined", r"请先定义‘\1’再使用", 原信息)
    if 类型 == "ZeroDivisionError":
        return 报错_除零
    if 类型 == "RecursionError":
        return 报错_递归
    if 类型 == "UnboundLocalError":
        return re.sub(
            r"(?:local variable|cannot access local variable) '(.*)' "
            r"(?:referenced before assignment|where it is not associated with a value)",
            r"请先对本地变量‘\1’赋值再引用",
            原信息,
        )
    if 类型 == "KeyError":
        return "字典中不存在此键：" + 原信息
    if 类型 == "TypeError":
        if _拼接类型错误.match(原信息):
            return _拼接类型错误.sub(r"字符串只能拼接字符串，请将“\1”先用 str() 转换", 原信息)
        if "'" in 原信息 and _含异常字样(原信息, _取项字样):
            if 匹配 := _不可取项.search(原信息):
                return f"{类型中文化(匹配.group(1))}{报错_按索引取项}"
        if _含异常字样(原信息, _缺参字样) and _参数缺失.match(原信息):
            return _参数缺失.sub(r"函数“\1”需要“\2”参数", 原信息)
    if 类型 == "IndexError" and 原信息 == "list index out of range":
        return 报错_列表索引
    if 类型 == "AttributeError":
        if 原信息 == "__enter__":
            return "需要添加此属性：" + 原信息 + 参考_enter
        if "'" in 原信息 and _含异常字样(原信息, _属性字样):
            if 匹配 := _缺少属性.search(原信息):
                return f"{类型中文化(匹配.group(1))}{报错_无属性}‘{匹配.group(2)}’"
    if 类型 == "FileNotFoundError":
        return re.sub(
            r"\[Errno 2\] No such file or directory: '(.*)'", r"没找到文件或路径：‘\1’", 原信息
        )
    if 类型 == "ModuleNotFoundError":
        return re.sub(r"No module named '(.*)'", r"没找到模块：‘\1’", 原信息)
    return 类型 + "：" + 原信息


_类型中文名 = {
    "NoneType": "空变量",
    "int": "整数变量",
    "bool": "真假变量",
    "function": "函数",
}


def 类型中文化(类型: str) -> str:
    """返回类型的中文说明，未收录的类型名原样返回。

    Args:
        类型: Python 类型名文本，例如传入 `int` 可得到“整数变量”。
    """
    return _类型中文名.get(类型, 类型)


def 异常处理返回类型逻辑型(
    function: Callable[_参数, _返回],
) -> Callable[_参数, _返回 | Literal[False]]:
    """包装同步函数，保留其名称、文档和调用签名。

    Args:
        function: 需要沿用布尔失败标志的函数。

    Returns:
        正常调用时返回原结果，捕获 Exception 后按显示级别打印提示并返回 False。
        KeyboardInterrupt 和 SystemExit 会继续传播。

    Examples:
        >>> from pyefun.系统 import 异常处理返回类型逻辑型
        >>> @异常处理返回类型逻辑型
        ... def 两倍(数):
        ...     return 数 * 2
        >>> 两倍(3)
        6
    """

    @wraps(function)
    def 包装(*args: _参数.args, **kwargs: _参数.kwargs) -> _返回 | Literal[False]:
        try:
            return function(*args, **kwargs)
        except Exception as 例外:
            if 异常显示信息 in (1, 2):
                名称 = getattr(function, "__name__", type(function).__name__)
                摘要 = f"函数异常 {名称} 时间 {datetime.now()}"
                if 异常显示信息 == 2:
                    摘要 += " \r\n" + "\n".join(报错信息(例外))
                print(摘要)
            return False

    return 包装


def _动态导包(包名: str, pip包名: str = "") -> ModuleType:
    """按需导入模块。仅在目标包缺失时提示安装，内部依赖或初始化错误原样抛出。"""
    try:
        return import_module(包名)
    except ModuleNotFoundError as 例外:
        if 例外.name == 包名.split(".")[0]:
            print(f"系统中没有 {包名} 模块请运行安装 pip install {pip包名 or 包名}")
        raise
