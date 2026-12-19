"""验证 UTF-8、类型转换和旧模块的 JSON 默认值。"""

import pytest

from pyefun.核心支持库.类型转换 import (
    json到文本,
    json解析,
    到字节集,
    到数值,
    到整数,
    到文本,
    到时间,
)


def test_文本字节往返():
    文本 = "中文🌍"
    字节 = 到字节集(str=文本)
    assert 字节 == 文本.encode()
    assert 到文本(bytes=字节) == 到文本(bytearray(字节)) == 文本
    with pytest.raises(UnicodeDecodeError):
        到文本(b"\xff")


def test_数值整数转换():
    assert 到数值("123.125") == 123.125
    assert 到整数("-123.125") == -123
    assert 到整数("3.5e2") == 350
    assert 到整数("9007199254740993") == 9007199254740993
    with pytest.raises(ValueError):
        到整数("不是数字")


def test_到时间():
    assert 到时间(str="2021-05-18").到文本() == "2021-05-18 00:00:00"
    assert 到时间(0).取时间戳() == 0


def test_旧路径的标准库默认格式():
    文本 = json到文本(obj={"x": "你好"})
    assert 文本 == r'{"x": "\u4f60\u597d"}'
    assert json解析(文本) == {"x": "你好"}
