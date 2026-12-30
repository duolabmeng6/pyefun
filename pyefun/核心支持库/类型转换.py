"""文本、字节、数字和日期时间转换，保留旧版 JSON 接口。"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

from .日期时间操作 import 创建日期时间, 日期时间

__all__ = ["json到文本", "json解析", "到字节集", "到数值", "到整数", "到文本", "到时间"]

_文本类型 = (str, bytes)
_位数检查下限 = sys.int_info.str_digits_check_threshold
_JSON解码器 = json.JSONDecoder()
_非JSON空白 = re.compile(r"[^ \t\r\n]")


def 到文本(bytes: bytes | bytearray | memoryview) -> str:
    """按 UTF-8 解码字节数据。

    Args:
        bytes: 要解码的 UTF-8 数据，可传字节串、字节数组或内存视图。

    Raises:
        UnicodeDecodeError: 输入中含有无效的 UTF-8 字节序列。
    """
    return str(bytes, encoding="utf-8")


def 到字节集(str: str) -> bytes:
    """将文本编码为 UTF-8 字节串。

    Args:
        str: 要编码的字符串，原有换行会保留。

    Examples:
        from pyefun.基础 import 到字节集, 到文本

        数据 = 到字节集("中文")
        assert len(数据) == 6
        assert 到文本(数据) == "中文"
    """
    return str.encode("utf-8")


def 到数值(val: str | bytes | float) -> float:
    """转换为浮点数，支持科学计数法文本。

    Args:
        val: 数值、十进制数字文本或对应的字节串。转换大整数时可能损失精度。

    Raises:
        ValueError: 内容无法按 float 的规则解析。
    """
    return float(val)


def 到整数(val: str | bytes | float) -> int:
    """转换为整数。小数和科学计数法先转换为浮点数，再向零截断。

    Args:
        val: 数值、数字文本或对应的字节串。整数文本直接解析以保留精度。

    Raises:
        ValueError: 内容无法转换、值为 NaN 或整数文本超过 Python 的位数限制。
        OverflowError: 浮点值为正无穷或负无穷。

    Examples:
        from pyefun.基础 import 到整数, 向下取整

        assert 到整数("9007199254740993") == 9007199254740993
        assert 到整数("-7.8") == -7
        assert 向下取整(-7.8) == -8
    """
    # 整数文本直接解析以保留精度。小数和科学计数法跳过必定失败的整数解析。
    if type(val) is str and ("." in val or "e" in val or "E" in val):
        return int(float(val))
    try:
        return int(val)
    except ValueError:
        # 位数上限由 int 执行。超长整数若经 float 重试，可能丢失低位或溢出。
        if isinstance(val, _文本类型) and len(val) > _位数检查下限:
            if isinstance(val, bytes):
                是整数 = bytes.strip(val).lstrip(b"+-").replace(b"_", b"").isdigit()
            else:
                是整数 = str.strip(val).lstrip("+-").replace("_", "").isdecimal()
            if 是整数:
                raise
        return int(float(val))


def 到时间(str: str | int) -> 日期时间:
    """将日期文本、"now" 或 Unix 秒时间戳转换为日期时间对象。

    Args:
        str: ISO 日期时间文本、"now" 或整数秒时间戳。无时区文本按 UTC 解析，整数按上海时区显示。
    """
    return 创建日期时间(str)


def json到文本(obj: Any) -> str:
    """沿用类型转换模块的标准库输出格式，根包另提供紧凑格式的同名函数。

    Args:
        obj: 可由 json.dumps 编码的 Python 对象，如字典、列表或字符串。

    Returns:
        JSON 字符串。此版本会转义中文，默认在逗号和冒号后加空格。

    Raises:
        TypeError: 对象或嵌套成员不受标准 JSON 编码器支持。

    Examples:
        from pyefun.核心支持库.类型转换 import json到文本
        from pyefun.数据处理 import json到文本 as 紧凑编码

        assert json到文本({"n": 2}) == '{"n": 2}'
        assert 紧凑编码({"n": 2}) == '{"n":2}'
    """
    return json.dumps(obj)


def _读取完整值(文本: str) -> Any:
    """从首字符解析一个值，末尾只能有 JSON 允许的四种空白。"""
    值, 结束 = _JSON解码器.raw_decode(文本)
    if 结束 != len(文本) and (多余 := _非JSON空白.search(文本, 结束)):
        raise json.JSONDecodeError("Extra data", 文本, 多余.start())
    return 值


def _解码JSON文本(文本: str) -> Any:
    # 与 loads → decode → raw_decode 保持相同调用深度，避免改变嵌套上限。
    # 有前导空白时交给 decode 定位首值，紧凑文本可省去首尾两次正则匹配。
    if 文本[0] in " \t\r\n":
        return _JSON解码器.decode(文本)
    return _读取完整值(文本)


def json解析(obj: str | bytes | bytearray) -> Any:
    """解析 JSON 文本或字节数据。

    Args:
        obj: 完整的 JSON 文本或其 UTF-8、UTF-16、UTF-32 字节数据。

    Returns:
        JSON 对象转成字典，数组转成列表，null 转成 None。

    Raises:
        JSONDecodeError: 输入不符合 JSON 语法。
        UnicodeDecodeError: 字节数据无法按识别到的编码解码。
    """
    if type(obj) is str and obj and obj[0] != "\ufeff":
        return _解码JSON文本(obj)
    return json.loads(obj)
