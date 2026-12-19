"""交叉核对文本接口约定，保留不能直接假定往返或等价的反例。"""

import re
from datetime import date

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun import 文本

_原文 = st.text(max_size=32) | st.text("aAßİΣς²３中🙂\u0301 -+\t\n　", max_size=32)
_宽度 = st.integers(-8, 48)


@given(_原文)
@example("ß")
@example("İς²")
def test_码点可逆但大小写不可逆(原文):
    """ß 翻转两次变为 ss，² 是数字却不属于十进制字符。"""
    字符列 = 文本.文本_逐字分割(原文)
    assert len(字符列) == 文本.取文本长度(原文)
    assert "".join(文本.字符(文本.取代码(字)) for 字 in 字符列) == 原文
    assert 文本.文本_颠倒(原文) == 文本.数组_转文本(reversed(字符列), "")
    assert 文本.到小写(原文) == 原文.casefold() == 文本.到小写(文本.到小写(原文))
    assert 文本.到大写(原文) == 原文.upper()
    assert 文本.文本_大小写翻转(原文) == 原文.swapcase()
    assert 文本.文本_单词首字母大写(原文) == 原文.title()
    assert 文本.文本_是否为大写字母(原文) == 原文.isupper()
    assert 文本.文本_是否为小写字母(原文) == 原文.islower()
    assert 文本.文本_是否为数字字母(原文) == 原文.isalnum()
    assert 文本.文本_是否为字母(原文) == 原文.isalpha()
    assert 文本.文本_是否为数字(原文) == 原文.isdigit()


@given(_原文, st.integers(-100, -1) | st.integers(0x110000, 0x110100))
def test_无效参数区分未命中和显式报错(原文, 无效值):
    assert 文本.寻找文本(原文, 无效值) == -1
    with pytest.raises(ValueError):
        文本.字符(无效值)
    with pytest.raises(ValueError):
        文本.文本区分_只取字母(原文, 无效值)
    with pytest.raises(ValueError):
        文本.分割文本(原文, "")


@given(_原文, _宽度)
@example("-中\t", 8)
@example("　 a \t", 2)
def test_对齐不截断且补零保留符号(原文, 宽度):
    填充 = max(0, 宽度 - len(原文))
    空格 = 文本.取空白文本(宽度 - len(原文))
    assert 空格 == " " * 填充
    assert 文本.文本_填充空格_左对齐(原文, 宽度) == 原文 + 空格
    assert 文本.文本_填充空格_右对齐(原文, 宽度) == 空格 + 原文
    assert 文本.文本_填充空格_居中(原文, 宽度) == 原文.center(宽度)
    位置 = int(原文.startswith(("-", "+")))
    零 = 文本.取重复文本(宽度 - len(原文), "0")
    assert 文本.文本_自动补零(原文, 宽度) == 原文[:位置] + 零 + 原文[位置:]
    assert 文本.删首尾空(原文) == 文本.删尾空(文本.删首空(原文)) == 原文.strip()
    assert 文本.删全部空(原文) == "".join(文本.分割文本(原文, " "))
    assert 文本.文本_TAB转空格(原文, 宽度) == 原文.expandtabs(宽度)


@given(st.text("a中.", max_size=32), st.text("a中.", min_size=1, max_size=3), _宽度, _宽度)
@example("aaaaa", "aa", 0, -1)
def test_区间统计按不重叠分割而倒找可重叠(原文, 词, 首, 尾):
    """精易接口的非正结束位置表示末尾，倒找文本则按 Python 切片解释。"""
    区间 = 原文[首 : 尾 if 尾 > 0 else None]
    assert 文本.文本_取出现次数(原文, 词, 首, 尾) == len(文本.分割文本(区间, 词)) - 1
    assert 文本.文本_判断文本前缀(原文, 词, 首, 尾) == 区间.startswith(词)
    assert 文本.文本_判断文本后缀(原文, 词, 首, 尾) == 区间.endswith(词)
    assert 文本.倒找文本(原文, 词, 首, 尾) == 原文.rfind(词, 首, 尾)
    assert 文本.strCut(原文, 词 + "$" + 词) == 文本.文本_取出中间文本(原文, 词, 词)
    assert 文本.strCut(原文, "$$") == 原文
    普通 = 文本.正则表达式(re.escape(词))
    链式 = 文本.正则表达式类(re.escape(词), 原文)
    assert 普通.搜索(原文) == 链式.取结果() == [词] * 原文.count(词)
    assert 普通.替换("!", 原文) == 链式.替换("!") == 原文.replace(词, "!")
    assert 链式.替换("!", 词) == 链式.替换("!") == "!"


@given(_宽度, st.random_module())
def test_随机文本至少一字且样例可识别(长度, 随机状态):
    for 类型, 字表 in enumerate(("a-z", "A-Z", "a-zA-Z")):
        字母 = 文本.文本_取随机字母(长度, 类型)
        assert re.fullmatch(f"[{字表}]{{{max(1, 长度)}}}", 字母)
    用户名 = 文本.文本_取随机字母和数字(长度)
    数字 = 文本.文本_取随机数字(长度)
    汉字 = 文本.文本_取随机汉字(长度)
    assert len(用户名) == len(数字) == len(汉字) == max(1, 长度)
    assert 用户名.isascii() and 用户名.isalnum()
    assert 文本.正则匹配用户名(用户名) == (用户名 if 3 <= 长度 <= 20 else None)
    assert 文本.正则匹配密码(用户名) == (用户名 if 6 <= 长度 <= 20 else None)
    assert 文本.正则匹配数字(数字) and 文本.正则匹配中文(汉字)
    assert len(文本.文本_取随机姓氏(长度 > 0)) == 1
    assert 文本.正则匹配IP地址(文本.文本_取随机IP())
    for 样例, 校验, 提取 in (
        (文本.文本_取随机手机号(), 文本.正则匹配手机号码, 文本.文本_取手机号码),
        (文本.文本_取随机邮箱(), 文本.正则匹配邮箱, 文本.文本_取邮箱号码),
        (f"https://example.test/{用户名}", 文本.正则匹配URL, 文本.文本_取网址),
    ):
        assert 校验(样例) == 样例 and 提取(f"记录 {样例} 结束") == [样例]


@given(st.dates(min_value=date(1000, 1, 1)), st.integers(0, 999999))
def test_数字字段的完整边界及候选范围(生日, 序号):
    邮编 = f"{序号:06}"
    号码 = f"100000{生日:%Y%m%d}{邮编[:3]}X"
    assert 文本.正则匹配身份证号码(号码) == 号码
    assert 文本.文本_取身份证号码(号码) == [号码]
    错月 = 号码[:10] + "13" + 号码[12:]
    assert 文本.文本_取身份证号码(错月) == [错月]
    assert 文本.正则匹配身份证号码(错月) is None
    assert 文本.正则匹配邮政编码(邮编) == 邮编
    assert 文本.文本_取邮政编码(f"0{邮编} {邮编} {邮编}０") == [邮编]
    assert 文本.文本_取QQ号码("1" + 邮编) == ["1" + 邮编]
    assert 文本.文本_取电话号码("010-10" + 邮编) == ["010-10" + 邮编]
    assert 文本.正则匹配银行卡号("1000" + 邮编) == "1000" + 邮编


@given(st.text("汉字", min_size=1, max_size=8))
def test_邮箱提取与整串校验各有例外(名字):
    """中文用户名只通过整串校验，连续点号只通过 ASCII 候选提取。"""
    中文地址 = 名字 + "@example.test"
    连点地址 = "a..b@example.test"
    assert 文本.正则匹配邮箱(中文地址) == 中文地址
    assert 文本.正则匹配邮箱(连点地址) is None
    assert 文本.文本_取邮箱号码(中文地址 + " " + 连点地址) == [连点地址]


@given(st.ip_addresses(v=4).map(str), st.integers(0, 99999))
@example("0.0.0.0", 65535)
@example("255.255.255.255", 65536)
def test_仅提取合法IPv4及有效端口(地址, 端口):
    无效 = "256." + 地址.split(".", 1)[1]
    assert 文本.正则匹配IP地址(地址) == 地址 and 文本.正则匹配IP地址(无效) is None
    端点 = f"{地址}:{端口}"
    记录 = f"{无效}:80 {端点} {地址}:65536"
    assert 文本.文本_取IP地址(记录) == [地址, 地址]
    assert 文本.文本_取IP跟端口(记录) == ([端点] if 端口 <= 65535 else None)


@settings(deadline=None)
@given(st.text("中国重庆银行音!ABC", max_size=12), st.text(max_size=4), st.booleans())
@example("行ABC", "-", True)
def test_拼音连接符位于每个读音之间(原文, 符号, 多音):
    """反例为连续英文被保留成一段，以及一个多音字产生多个读音。"""
    库 = pytest.importorskip("pypinyin")
    读音 = 库.pinyin(原文, style=库.Style.NORMAL, heteronym=多音, strict=False)
    预期 = 符号.join(音 for 组 in 读音 for 音 in 组)
    assert 文本.文本_汉字转拼音(原文, 符号, 遍历多音=多音) == 预期


@given(st.one_of(st.text("0123456789.٠４ +\n%/x_", max_size=24), st.ip_addresses(v=4).map(str)))
@example("001.2.3.4")
@example("1.2.3.4\n")
@example("1.2.3.４")
@example("1234.0.0.1")
def test_IP匹配保留传入对象和标准库边界(原文):
    from ipaddress import IPv4Address

    class 替代文本(str):
        def __str__(self):
            return "127.0.0.1"

    for 输入 in (原文, 替代文本(原文), 原文.encode(), 0, -1):
        try:
            IPv4Address(输入)
        except ValueError:
            assert 文本.正则匹配IP地址(输入) is None
        else:
            assert 文本.正则匹配IP地址(输入) is 输入


@given(st.text(st.characters(max_codepoint=127), max_size=512), st.integers(-20, 24))
@example("abc123" * 100, 8)
@example("A" * 256 + "\t\r\n", -1)
def test_ASCII按原顺序保留字母和数字并沿用制表位(原文, 宽度):
    class 自定义(str):
        def translate(self, 表):
            return "不能调用"

        def expandtabs(self, tabsize=8):
            return "遵循子类"

    for 值 in (原文, 自定义(原文)):
        assert 文本.文本_TAB转空格(值, 宽度) == 值.expandtabs(宽度)
        for 类型, 模式 in enumerate(("[a-zA-Z]+", "[A-Z]+", "[a-z]+")):
            assert 文本.文本区分_只取字母(值, 类型) == ("".join(re.findall(模式, 原文)) or None)
        assert 文本.文本区分_只取数字(值) == ("".join(re.findall(r"\d+", 原文)) or None)


def test_无制表符时也检查宽度和保留自定义编码():
    class 自定义(str):
        def encode(self, *args, **kwargs):
            return b"custom"

    from pyefun import 编码_USC2到ANSI

    assert 编码_USC2到ANSI(自定义("中文")) == "custom"
    for 宽度 in (1.5, None, 2**100, -(2**100)):
        with pytest.raises((TypeError, OverflowError)) as 预期:
            "中文".expandtabs(宽度)
        with pytest.raises(type(预期.value)):
            文本.文本_TAB转空格("中文", 宽度)


@given(
    st.text(st.characters(max_codepoint=127), max_size=200),
    st.integers(0, 3),
    st.booleans(),
    st.integers(0, 1),
    st.booleans(),
)
@example("a\x00b\tc\r\n", 2, True, 1, False)
@example("", 3, False, 0, True)
def test_纯ASCII拼音与整段非汉字处理一致(原文, 风格, 多音, 处理, 严格):
    库 = pytest.importorskip("pypinyin")
    类型 = (库.Style.NORMAL, 库.Style.TONE, 库.Style.INITIALS, 库.Style.FIRST_LETTER)
    列表 = 库.pinyin(
        原文, style=类型[风格], heteronym=多音, errors=("default", "ignore")[处理], strict=严格
    )
    预期 = "-".join(音 for 组 in 列表 for 音 in 组)
    assert 文本.文本_汉字转拼音(原文, "-", 风格, 多音, 处理, 严格) == 预期
