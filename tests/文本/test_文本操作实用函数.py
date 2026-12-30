"""按标记提取、样例数据、文本判断和延迟导入的回归测试。"""

import re
import sys
from ipaddress import IPv4Address
from random import Random

import pytest

from pyefun.核心易函数支持库 import 文本操作实用函数 as 文本


def test_按边界取文本():
    assert 文本.strCut("123abc123", "123$123") == "abc"
    assert 文本.strCut("123abc456", "abc$") == "456"
    assert 文本.strCut("123abc456", "$abc") == "123"
    assert 文本.strCut("123abc456", "abc") == "456"
    assert 文本.strCut("保留原文", "a$b$c") == "保留原文"
    assert 文本.文本_取左边("春夏秋冬", "秋") == "春夏"
    assert 文本.文本_取右边("春夏秋冬", "夏") == "秋冬"
    assert 文本.文本_取出中间文本("abba", "a", "a") == "bb"
    assert 文本.文本_取出中间文本("abc", "(", ")") == ""
    assert 文本.文本_取出中间文本("(abc", "(", ")") == ""


def test_批量提取空边界和重复边界():
    提取 = 文本.文本_取中间_批量
    assert 提取("abc123efg,abc123efg,abc123efg", "abc", "efg") == ["123"] * 3
    assert 提取("[甲][][乙][丙", "[", "]") == ["甲", "乙"]
    assert 提取("|甲||乙|", "|", "|") == ["甲", "乙"]
    assert 提取("abc", "", "c") == []
    assert 提取("abc", "a", "") == []


def test_随机样本满足格式():
    assert re.fullmatch(r"[a-z]{10}", 文本.文本_取随机字母(10, 0))
    assert re.fullmatch(r"[A-Z]{10}", 文本.文本_取随机字母(10, 1))
    assert re.fullmatch(r"[A-Za-z]{10}", 文本.文本_取随机字母(10))
    assert re.fullmatch(r"[a-z]", 文本.文本_取随机字母(0, -1))
    assert re.fullmatch(r"[0-9A-Za-z]{10}", 文本.文本_取随机字母和数字(10))
    assert re.fullmatch(r"[0-9]{10}", 文本.文本_取随机数字(10))
    assert re.fullmatch(r"[\u4e00-\u9fff]{10}", 文本.文本_取随机汉字(10))
    for 常见 in [True, False]:
        assert re.fullmatch(r"[\u4e00-\u9fff]", 文本.文本_取随机姓氏(常见))
    assert re.fullmatch(r"1[3-9][0-9]{9}", 文本.文本_取随机手机号())
    assert re.fullmatch(r"[a-z0-9]+@[a-z0-9]+\.[a-z]+", 文本.文本_取随机邮箱())
    assert IPv4Address(文本.文本_取随机IP()).version == 4


def test_单字符和长串共用原有随机序列(monkeypatch):
    对照 = Random(42)
    随机源 = Random(42)
    monkeypatch.setattr(文本, "random", 随机源)
    for 数量 in (1, 0, -1, 8, 1, 2):
        预期 = 对照.choices("0123456789", k=max(1, 数量))
        assert 文本.文本_取随机数字(数量) == "".join(预期)
    assert 随机源.getstate() == 对照.getstate()


def test_删除边界():
    assert 文本.文本_删左边("123abc123", 3) == "abc123"
    assert 文本.文本_删右边("123abc123", 3) == "123abc"
    assert 文本.文本_删中间("123abc123", 3, 3) == "123123"
    assert 文本.文本_删中间("abc", -2, 1) == "ac"
    assert 文本.文本_删中间("abc", 1, -1) == "abc"
    for 删除 in [文本.文本_删左边, 文本.文本_删右边]:
        assert 删除("abc", 0) == "abc"
        assert 删除("abc", 4) == ""


def test_字符和关键字():
    assert 文本.文本_取出文本中汉字("你好,祖国,hello") == "你好祖国"
    assert 文本.文本_逐字分割("你a🙂") == ["你", "a", "🙂"]
    assert 文本.文本_颠倒("你好,祖国,hello") == "olleh,国祖,好你"
    assert 文本.文本_是否为汉字("你好祖国")
    assert not 文本.文本_是否为汉字("你好祖国123")
    assert not 文本.文本_是否为汉字("")
    assert 文本.文本区分_只取字母("123Abc123") == "Abc"
    assert 文本.文本区分_只取字母("123Abc123", type=1) == "A"
    assert 文本.文本区分_只取字母("123Abc123", type=2) == "bc"
    assert 文本.文本区分_只取字母("123") is None
    with pytest.raises(ValueError):
        文本.文本区分_只取字母("abc", 3)
    assert 文本.文本区分_只取数字("123abc123") == "123123"
    assert 文本.文本区分_只取数字("abc") is None
    assert 文本.判断文本("123abc123", ["123"])
    assert 文本.判断文本("123abc123", "abc")
    assert not 文本.判断文本("你好", ["123"])
    assert 文本.判断文本s("123abc123你好", ["aaa", "你好"]) == "你好"
    assert 文本.判断文本s("123abc123", ["abc", "123"]) == "abc"
    assert 文本.判断文本s("123abc123", "abc") == "abc"
    assert 文本.判断文本s("123abc123", ["xyz"]) == ""


@pytest.mark.parametrize(
    ("函数", "原文", "结果"),
    [
        (
            文本.文本_取手机号码,
            "号13588899988 13588899987 1,123456789",
            ["13588899988", "13588899987"],
        ),
        (文本.文本_取IP地址, "192.168.1.1 256.0.0.1", ["192.168.1.1"]),
        (文本.文本_取电话号码, "010-33366669", ["010-33366669"]),
        (文本.文本_取QQ号码, "666655555", ["666655555"]),
        (文本.文本_取邮政编码, "520420 010000 1234567", ["520420", "010000"]),
        (文本.文本_取身份证号码, "44666655559999666", ["44666655559999666"]),
        (文本.文本_取网址, "网址https://example.net 结束", ["https://example.net"]),
        (文本.文本_取IP跟端口, "192.168.0.1:9 0.0.0.0:65536", ["192.168.0.1:9"]),
        (文本.文本_取邮箱号码, "邮件A.b+tag@example.org", ["A.b+tag@example.org"]),
    ],
)
def test_提取全部候选值(函数, 原文, 结果):
    assert 函数(原文) == 结果
    assert 函数("无匹配") is None


def test_分类和计数():
    assert 文本.文本_取双字节字符("你好hello123,./") == "你好"
    assert 文本.文本_大小写翻转("abc ABC") == "ABC abc"
    assert 文本.文本_是否为大写字母("ABC")
    assert not 文本.文本_是否为大写字母("abc ABC")
    assert 文本.文本_是否为小写字母("abc")
    assert 文本.文本_是否为字母("abcABC汉")
    assert not 文本.文本_是否为字母("abc123")
    assert 文本.文本_是否为数字字母("abc123")
    assert 文本.文本_是否为数字("123")
    assert not 文本.文本_是否为数字("a123")
    assert 文本.文本_取出现次数("AAAA", "AA") == 2
    assert 文本.文本_取出现次数("AAAA", "AA", 1, 3) == 1


def test_填充和对齐():
    assert 文本.文本_单词首字母大写("apple") == "Apple"
    assert 文本.文本_填充空格_居中("apple", 10) == "  apple   "
    assert 文本.文本_填充空格_左对齐("apple", 10) == "apple     "
    assert 文本.文本_填充空格_右对齐("apple", 10) == "     apple"
    assert 文本.文本_自动补零("-1", 5) == "-0001"
    assert 文本.数组_转文本(["a", "b", "c"], "-") == "a-b-c"
    assert 文本.数组_转文本(["a", "b"]) == "a\r\nb"
    assert 文本.文本_判断文本前缀("pro_apple", "pro")
    assert 文本.文本_判断文本前缀("pro_apple", "apple", 4)
    assert 文本.文本_判断文本后缀("pro_apple", "apple")
    assert 文本.文本_判断文本后缀("pro_apple", "pro", 结束的位置=3)
    assert 文本.文本_TAB转空格("a\tpro_apple", 4) == "a   pro_apple"


def test_拼音连接符与风格():
    pytest.importorskip("pypinyin")
    assert 文本.文本_汉字转拼音("祖国你好", " ") == "zu guo ni hao"
    assert 文本.文本_汉字转拼音("中国!", 拼音风格=3, 无拼音处理=1) == "zg"
    assert 文本.文本_汉字转拼音("中国", "-", 拼音风格=1) == "zhōng-guó"


def test_拼音依赖缺失提示(monkeypatch):
    monkeypatch.setitem(sys.modules, "pypinyin", None)
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[text\]"):
        文本.文本_汉字转拼音("中国")
