"""基础文本接口的边界、参数兼容性与字符语义。"""

import pytest

from pyefun.核心支持库 import 文本操作 as 文本


def test_长度与码点():
    assert 文本.取文本长度("你好🙂a") == 4
    assert 文本.字符(字节型=65) == "A"
    assert 文本.取代码("a") == 97
    assert 文本.取代码("") == 0
    assert 文本.字符(文本.取代码("中英")) == "中"
    with pytest.raises(ValueError):
        文本.字符(-1)


@pytest.mark.parametrize(
    ("数量", "左", "右"),
    [(-1, "", ""), (0, "", ""), (2, "春夏", "秋冬"), (8, "春夏秋冬", "春夏秋冬")],
)
def test_按长度截取(数量, 左, 右):
    assert 文本.取文本左边("春夏秋冬", 数量) == 左
    assert 文本.取文本右边("春夏秋冬", 数量) == 右


def test_中间截取():
    assert 文本.取文本中间("123abc123", 起始取出位置=3, 欲取出字符的数目=3) == "abc"
    assert 文本.取文本中间("123abc123", 3, 10) == "abc123"
    assert 文本.取文本中间("abcdef", -2, 2) == "ef"
    assert 文本.取文本中间("abcdef", 0, -1) == ""
    assert 文本.取文本中间("abcdef", 7, 1) == ""


def test_限定查找范围():
    assert 文本.寻找文本("祖国你好", "你好") == 2
    assert 文本.寻找文本("ABCDEFGA", "A") == 0
    assert 文本.寻找文本("ABCDEFGA", "A", 起始搜寻位置=1) == 7
    assert 文本.寻找文本("ABCDEFGA", "A", 1, 7) == -1
    assert 文本.倒找文本("ABCDEFGAa", "A", 2) == 7
    assert 文本.倒找文本("ABCDEFGA", "A", 结束的位置=7) == 0
    assert 文本.倒找文本("ABC", "a") == -1
    assert 文本.寻找文本("abc", None) == -1


def test_大小写和全半角():
    assert 文本.到大写("abc") == "ABC"
    assert 文本.到小写("Straße") == "strasse"
    半角 = " abc123,./;'[]~中文\n"
    全角 = "　ａｂｃ１２３，．／；＇［］～中文\n"
    assert 文本.到全角(半角) == 全角
    assert 文本.到半角(全角) == 半角
    可打印字符 = "".join(chr(码点) for 码点 in range(32, 127))
    assert 文本.到半角(文本.到全角(可打印字符)) == 可打印字符


def test_空白与重复():
    assert 文本.删首空(" \t abc ") == "abc "
    assert 文本.删尾空(" abc \n") == " abc"
    assert 文本.删首尾空("　a b　") == "a b"
    assert 文本.删全部空(" a b \t　") == "ab\t　"
    assert 文本.取空白文本(3) == "   "
    assert 文本.取重复文本(2, "你好") == "你好你好"
    assert 文本.取重复文本(-1, "x") == ""


def test_替换与分割():
    assert 文本.子文本替换("1234567890123", "123", "") == "4567890"
    assert 文本.子文本替换("1234567890123", "123", "", 替换进行的次数=1) == "4567890123"
    assert 文本.子文本替换("abc", "", "A") == "abc"
    assert 文本.分割文本("a,,b,") == ["a", "", "b", ""]
    assert 文本.分割文本("1 2 3 4 ", " ", 要返回的子文本数目=2) == ["1", "2", "3 4 "]
    assert 文本.分割文本("") == [""]
    with pytest.raises(ValueError):
        文本.分割文本("abc", "")
