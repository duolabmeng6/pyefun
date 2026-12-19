"""文本、字节、数字和日期时间转换，保留旧版 JSON 接口。"""

from __future__ import annotations

import json
import sys
from typing import Any

from .日期时间操作 import 创建日期时间, 日期时间

__all__ = ["json到文本", "json解析", "到字节集", "到数值", "到整数", "到文本", "到时间"]

_文本类型 = (str, bytes)
_位数检查下限 = sys.int_info.str_digits_check_threshold


def 到文本(bytes: bytes | bytearray | memoryview) -> str:
    """按 UTF-8 解码字节数据，无效字节会引发 UnicodeDecodeError。"""
    return str(bytes, encoding="utf-8")


def 到字节集(str: str) -> bytes:
    """将文本编码为 UTF-8 字节串。"""
    return str.encode("utf-8")


def 到数值(val: str | bytes | float) -> float:
    """转换为浮点数，支持科学计数法文本。"""
    return float(val)


def 到整数(val: str | bytes | float) -> int:
    """保留整数精度。整数文本超出 Python 位数限制抛出 ValueError。小数和科学计数法按浮点数向零截断。"""
    # 常见的小数文本直接解析，避免批量转换时每一项都先触发 ValueError。
    if type(val) is str and "." in val:
        val = float(val)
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
    """将日期文本、"now" 或 Unix 秒时间戳转换为日期时间对象。"""
    return 创建日期时间(str)


def json到文本(obj: Any) -> str:
    """沿用类型转换模块的标准库输出格式，根包另提供紧凑格式的同名函数。"""
    return json.dumps(obj)


def json解析(obj: str | bytes | bytearray) -> Any:
    """解析 JSON 文本或字节数据。"""
    return json.loads(obj)
