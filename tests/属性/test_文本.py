"""检查两套中文接口在 Unicode、分隔符和临时正则模式下的一致性。"""

import re
import string
from enum import Enum

from hypothesis import example, given
from hypothesis import strategies as st

from pyefun import 文本

_混排 = st.text("aAbB中汉字🙂０3²ßİ\u0301\t\n　，￥\0", max_size=48)
_原文 = _混排 | st.text(max_size=48)
_位置 = st.integers(-60, 60) | st.integers()
_标记 = st.text("ab中$[]|", max_size=3)


@given(_原文, _位置, _位置)
@example("甲🙂乙", -2, 2)
@example("甲🙂乙", 0, -1)
def test_按长度截取与删除互补(原文, 起点, 数量):
    """c72ade2 修复负索引及非正长度。用删除后可复原的条件交叉检验。"""
    左 = 文本.取文本左边(原文, 数量)
    右 = 文本.取文本右边(原文, 数量)
    assert 左 + 文本.文本_删左边(原文, 数量) == 原文
    assert 文本.文本_删右边(原文, 数量) + 右 == 原文
    assert len(左) == len(右) == min(len(原文), max(数量, 0))

    剩余 = 原文[起点:]
    插入点 = len(原文) - len(剩余)
    片段 = 文本.取文本中间(原文, 起点, 数量)
    删除后 = 文本.文本_删中间(原文, 起点, 数量)
    assert 片段 == 文本.取文本左边(剩余, 数量)
    assert 删除后[:插入点] + 片段 + 删除后[插入点:] == 原文


@given(_原文, _标记, _标记, st.integers(-60, 60))
@example("甲", "", "乙", -1)
@example("aaaaa", "aa", "b", 1)
def test_替换等于分割再连接且保留空目标例外(原文, 目标, 新串, 次数):
    """7c86fa1 保留空目标原文，其他情况按不重叠分割的边界替换。"""
    结果 = 文本.子文本替换(原文, 目标, 新串, 替换进行的次数=次数)
    if not 目标:
        assert 结果 == 原文
    else:
        分段 = 文本.分割文本(原文, 目标, 要返回的子文本数目=次数)
        assert 目标.join(分段) == 原文
        assert 新串.join(分段) == 结果


@given(st.text("ab中[]|$\n", max_size=60), _标记, _标记)
@example("|甲||乙|", "|", "|")
@example("[][甲][乙", "[", "]")
@example("ab", "", "b")
def test_批量边界等价于最短非重叠匹配(原文, 左, 右):
    """c72ade2 规定空边界返回空列表，单次取中间仍接受开放边界。"""
    全部 = 文本.文本_取中间_批量(原文, 左, 右)
    if 左 and 右:
        匹配 = re.findall(re.escape(左) + "(.*?)" + re.escape(右), 原文, re.DOTALL)
        assert 全部 == [项 for 项 in 匹配 if 项]
        assert 文本.文本_取出中间文本(原文, 左, 右) == (匹配[0] if 匹配 else "")
    else:
        assert 全部 == []


def test_批量提取按字面匹配密集单字符边界():
    for 左, 右 in [("[", "]"), ("\\", "^"), ("【", "】"), ("\n", "\0"), ("-", "[")]:
        片段 = 左 + 右 + 左 + "文\nZ" + 右 + 左 + 左 + "🌙" + 右
        原文 = 片段 * 150 + 左 * 10000
        assert 文本.文本_取中间_批量(原文, 左, 右) == ["文\nZ", 左 + "🌙"] * 150
    assert 文本.文本_取中间_批量("[]" * 1500, "[", "]") == []
    assert 文本.文本_取中间_批量("||甲|" * 400, "|", "|") == ["甲"] * 200


def test_批量提取长文本保留查找重载和多字符边界():
    class 自定义文本(str):
        def find(self, *args):
            return -1

    assert 文本.文本_取中间_批量(自定义文本("[甲]" * 500), "[", "]") == []
    assert 文本.文本_取中间_批量("{{甲}}{{}}" * 150, "{{", "}}") == ["甲"] * 150
    assert 文本.文本_取中间_批量("aabaa甲b" * 200, "aa", "b") == ["甲"] * 200
    assert 文本.文本_取中间_批量("bbb甲b!bb乙b!" * 120, "bb", "b") == ["乙"] * 120


@given(st.text("ab中$[]|", max_size=40), _标记)
@example("春夏秋冬", "夏秋")
@example("abc", "ac")
@example("abc", "")
def test_分隔符检索和整词判断(原文, 标记):
    """7da1bbf 用空串表示边界缺失。5d1e909 将单个字符串视作整个关键字。"""
    位置 = 文本.寻找文本(原文, 标记)
    assert 文本.判断文本(原文, 标记) == (位置 != -1)
    assert 文本.判断文本s(原文, 标记) == (标记 if 标记 in 原文 else "")
    之前 = 文本.文本_取左边(原文, 标记)
    之后 = 文本.文本_取右边(原文, 标记)
    if not 标记:
        assert 之前 == 之后 == 原文
    elif 标记 not in 原文:
        assert 位置 == -1
        assert 之前 == 之后 == ""
    else:
        assert 之前 + 标记 + 之后 == 原文
        assert 位置 == len(之前) == 原文.index(标记)


@given(_原文, st.lists(_标记, max_size=15))
@example("乙甲乙", ["丙", "甲", "乙"])
@example("甲", ["", "甲"])
def test_多关键字按传入顺序选择首个命中(原文, 关键字):
    命中 = [词 for 词 in 关键字 if 词 in 原文]
    assert 文本.判断文本(原文, iter(关键字)) == bool(命中)
    assert 文本.判断文本s(原文, iter(关键字)) == (命中[0] if 命中 else "")


@given(st.lists(st.integers(0, 9999), max_size=12))
@example([])
@example([3, 8, 3])
def test_混合记录提取只保留目标字段及顺序(编号):
    网址 = [f"https://example.org/item/{i}" for i in 编号]
    邮箱 = [f"a.{i}+tag@example.org" for i in 编号]
    原文 = "无链接记录\n" + "\n".join(f"订单 {链接} {地址}" for 链接, 地址 in zip(网址, 邮箱))
    assert 文本.文本_取邮箱号码(原文) == (邮箱 or None)
    assert 文本.文本_取网址(原文) == (网址 or None)


_邮箱片段 = (
    st.text("ab9._+-@\n中 ", max_size=40)
    | st.sampled_from(("a@b.cc", "foo+bar@example.test", "@", "a@x.", "日志 " * 100))
    | st.integers(62, 66).map(lambda n: "x" * n + "@a." + "b" * n)
)


@given(st.lists(_邮箱片段, max_size=12).map("".join))
@example("x" * 350 + "@a.b")
@example("a@b.cc" + " " * 256 + "c@" + "d" * 300 + ".cn@e.fa")
@example("错误@ " + "记录" * 300 + "a@b.c")
@example("a@b.cc " * 80)
@example("列表" * 200 + "x@")
def test_稀疏与密集邮箱提取等价于完整扫描(原文):
    """覆盖用户名截断、长域名、紧邻地址及无效 @，检查贪婪且互不重叠的匹配。"""
    预期 = re.findall(r"[a-zA-Z0-9_.+-]{1,64}@[a-zA-Z0-9.-]+\.[a-zA-Z]{1,63}", 原文)
    assert 文本.文本_取邮箱号码(原文) == (预期 or None)


class _枚举文本(str, Enum):
    英文 = "abc"
    混排 = "ａｂｃ中"


@given(st.sampled_from(list(_枚举文本)), _位置, st.integers(max_value=0))
@example(_枚举文本.英文, 0, 0)
def test_字符串枚举沿用切片和转换的返回类型(原文, 起点, 数量):
    for 结果 in (文本.文本_删左边(原文, 数量), 文本.文本_删中间(原文, 起点, 数量)):
        assert type(结果) is str and 结果 == 原文.value
    半角 = 文本.到半角(原文)
    assert type(半角) is str and 半角 == 文本.到半角(原文.value)


@given(_原文)
@example("！!　 ")
def test_宽度转换是幂等投影(原文):
    """混合全半角会合并字符，只有规范化后的文本才能无损往返。"""
    半角 = 文本.到半角(原文)
    全角 = 文本.到全角(原文)
    assert len(原文) == len(半角) == len(全角)
    assert 文本.到半角(半角) == 文本.到半角(全角) == 半角
    assert 文本.到全角(全角) == 文本.到全角(半角) == 全角
    if 原文.isascii():
        assert 半角 == 原文


@given(_原文)
@example("０0AＢ中²a")
@example("abc123XYZ")
@example("AB-8072-R")
@example("文A1_" * 8)
@example("文A1_" * 8 + "Z")
@example("ＡʰZ汉𝟞𝟠号١٢⑤Ⅲ４e²3\udfff")
@example("订单Aa_0123" * 256 + "৫")
@example("订单Aa_0123" * 256 + "²")
def test_筛选按码点保序且不混淆汉字与非ASCII(原文):
    汉字 = "".join(字 for 字 in 原文 if "\u4e00" <= 字 <= "\u9fff")
    assert 文本.文本_取出文本中汉字(原文) == 汉字
    assert 文本.文本_是否为汉字(原文) == bool(汉字 and 原文 == 汉字)
    assert 文本.文本_取双字节字符(原文) == "".join(字 for 字 in 原文 if ord(字) > 255)
    for 类型, 字表 in enumerate(
        (string.ascii_letters, string.ascii_uppercase, string.ascii_lowercase)
    ):
        预期 = "".join(字 for 字 in 原文 if 字 in 字表)
        assert 文本.文本区分_只取字母(原文, type=类型) == (预期 or None)
    数字 = "".join(字 for 字 in 原文 if 字.isdecimal())
    assert 文本.文本区分_只取数字(原文) == (数字 or None)


def test_长文筛选跨块保序():
    前缀 = "汉" * 65535
    原文 = 前缀 + "Aa12" + 前缀 + "03Z"
    assert 文本.文本区分_只取字母(原文) == "AaZ"
    assert 文本.文本区分_只取数字(原文) == "1203"
    assert 文本.文本区分_只取数字(原文 + "３") == "1203３"
    assert 文本.文本区分_只取字母(前缀 * 3) is None


def test_长文筛选数字保留原字符和先后次序():
    编号 = "单号=A01234-" * 3000
    订单数字 = "01234" * 3000
    for 尾部, 期望 in [("中", ""), ("３-٤²𝟡", "３٤𝟡"), ("\ud8006", "6")]:
        原文 = 编号 + 尾部 + "x" * 65536 + "入口=９9"
        assert 文本.文本区分_只取数字(原文) == 订单数字 + 期望 + "９9"
    assert 文本.文本区分_只取数字("订单1份" * 2000) == "1" * 2000
    assert 文本.文本区分_只取数字("订单1份" * 2000 + "３") == "1" * 2000 + "３"
    assert 文本.文本区分_只取数字("A-１２٣X.2" * 2000) == "１２٣2" * 2000
    assert 文本.文本区分_只取数字("ABC²一二三" * 1000) is None


def test_长文筛选汉字和双字节字符分别保留各自的边界():
    前缀 = "x" * 16383
    原文 = 前缀 + "\u4dff一\u9fff\ua000" + "z" * 32768 + "\xffĀé３🐉文"
    assert 文本.文本_取出文本中汉字(原文) == "一\u9fff文"
    assert 文本.文本_取双字节字符(原文) == "\u4dff一\u9fff\ua000Ā３🐉文"
    代理项 = 前缀 + "\ud800\udfff甲" + "a" * 100 + "\udc00"
    assert 文本.文本_取出文本中汉字(代理项) == "甲"
    assert 文本.文本_取双字节字符(代理项) == "\ud800\udfff甲\udc00"
    assert 文本.文本_取出文本中汉字("中文" * 9000) == "中文" * 9000


def test_中英文混排筛选读取原文():
    class 自定义(str):
        def encode(self, *args, **kwargs):
            raise AssertionError("筛选不调用自定义编码")

    原文 = 自定义("文A½３b5😀")
    assert 文本.文本区分_只取字母(原文) == "Ab"
    assert 文本.文本区分_只取数字(原文) == "３5"
    assert 文本.文本区分_只取数字(自定义("文2")) == "2"
    长文 = 自定义("A" * 3000 + 原文)
    assert 文本.文本_取出文本中汉字(长文) == "文"
    assert 文本.文本_取双字节字符(长文) == "文３😀"


@given(_原文 | st.text(string.ascii_letters, max_size=20) | st.text(string.digits, max_size=20))
@example("０１２３４５")
@example("012345")
@example("13900000000")
@example("abc\n")
def test_整串校验须与原正则的字符集合相同(原文):
    for 函数, 模式 in (
        (文本.正则匹配数字, r"[0-9]+"),
        (文本.正则匹配英文, r"[a-zA-Z]+"),
        (文本.正则匹配中文, r"[\u4e00-\u9fff]+"),
        (文本.正则匹配邮政编码, r"[0-9]{6}"),
        (文本.正则匹配手机号码, r"1[3-9][0-9]{9}"),
    ):
        assert 函数(原文) == (原文 if re.fullmatch(模式, 原文) else None)


class _重载文本(str):
    def __len__(self):
        return 0

    def __contains__(self, 内容):
        return False

    def find(self, *参数):
        return -1

    def isascii(self):
        return False

    isdecimal = isalpha = isascii

    def translate(self, 表):
        return super().translate(表) + "!"


@given(_原文)
@example("000001")
@example("AbC")
@example("https://example.org/ a@b.cn")
def test_正则按底层文本匹配而半角转换保留自定义方法(原文):
    值 = _重载文本(原文)
    for 校验 in (文本.正则匹配数字, 文本.正则匹配英文, 文本.正则匹配邮政编码):
        assert 校验(值) is (值 if 校验(原文) else None)
    assert 文本.文本_取邮箱号码(值) == 文本.文本_取邮箱号码(原文)
    assert 文本.文本_取网址(值) == 文本.文本_取网址(原文)
    assert 文本.到半角(值) == 文本.到半角(原文) + "!"


_表达式 = st.lists(
    st.sampled_from(("a", "b", "()", "(x?)", "#", "(a)?", "\n", " ", "(中)", "(a|b)")),
    min_size=1,
    max_size=8,
).map("".join)


@given(
    _表达式, st.text("aA b#中x\n", max_size=20), st.sampled_from([re.I, re.M, re.X, re.X | re.I])
)
@example("#()", "", re.X)
@example("(a|b)#(中)", "A#中b", re.X | re.I)
def test_临时正则模式下分组与本次匹配一致(表达式, 内容, 临时模式):
    """ce7c99c 的精易接口与 c72ade2 的临时模式应按同一组匹配读取。"""
    对象 = 文本.正则表达式类(表达式, 内容)
    del 对象._捕获组数  # 模拟从旧版本恢复的实例。
    for 模式 in (None, 临时模式, 0):
        if 模式 is not None:
            对象.匹配(内容, 模式=模式)
        模板 = re.compile(表达式, 模式 or re.I | re.M)
        匹配 = list(模板.finditer(内容))
        assert 对象.取匹配数量() == len(匹配)
        assert 对象.取子匹配数量() == (模板.groups if 匹配 else 0)
        for i, 项 in enumerate(匹配):
            分组 = 项.groups(default="")
            for j, 值 in enumerate(分组):
                assert 对象.取子匹配文本(i, j) == 值
            assert 对象.取子匹配文本(i, len(分组)) is False
        assert 对象.取匹配文本(len(匹配)) is False


@given(
    st.lists(
        st.sampled_from(
            [
                "1.2.3.4:00080",
                "0.0.0.0:65535",
                "999.1.2.3:80",
                "300.1.1.1:123.4.5.6:80",
                "1.01.2.3:80",
                "255.255.255.255:65536",
                "010-12345678",
                "1234-1234567",
                "13900000000",
                "13900000000２",
                "２13900000000",
                "١",
                "²",
                "...",
                "a@b.cn",
                "abc+def://x://z	中",
                "https://example.org/地址?x=a",
                "2026-12-19 09:00:00",
                "://",
                "123://abc",
                "/api/status",
                " \t\n",
                "1" * 80,
                "无字段 " * 90,
                "x" * 1024,
            ]
        ),
        max_size=30,
    )
)
@example(["x" * 500, "://", "x" * 260, " a://b ", "g" * 1000, "://second"])
@example(["123://error@a://b", " x://" + "h" * 512, " abc://z"])
@example(["x" * 500, "255.255.255.255:65535", "x" * 260, "010-12345678"])
@example([".", " " * 300, "111.222.0.8:90²", " " * 512, "13900000000", "\n", "1.2.3.4:0011"])
def test_稀疏与密集字段都按原表达式提取(片段):
    """包含前后数字约束、首个分隔符无效、多次命中和字符串子类。"""
    _对照日志字段(片段)


def test_四个地址段使用相同的范围和前导零规则():
    for 位置 in range(4):
        for 数字 in ("0", "1", "01", "99", "100", "249", "250", "255", "256", "２", "9\n"):
            各段 = ["192", "0", "2", "1"]
            各段[位置] = 数字
            地址 = ".".join(各段)
            合法 = 数字.isascii() and 数字.isdigit() and str(int(数字)) == 数字 and int(数字) <= 255
            assert 文本.正则匹配IP地址(地址) is (地址 if 合法 else None)
            _对照日志字段([地址, ":80"])


def test_端口保留前导零和匹配顺序():
    # 非法首地址仍占用冒号后的 192，不能从这三位重新匹配下一条地址。
    原文 = (
        "300.0.0.1:192.0.2.9:80 192.0.2.1:00000 192.0.2.2:00080 "
        "192.0.2.3:65535 192.0.2.4:65536 192.0.2.5:000001 192.0.2.6:80２ "
        "192.0.2.7:8888² 192.0.2.8:9 192.0.2.9:99 192.0.2.10:999"
    )
    for 前缀 in ("", "单价 1.00 费率 0.50 " * 25, "文件.txt " + "文" * 400):
        _对照日志字段([前缀, 原文, " ", 原文])
    # 首个点离其余点很远。之后的无效标记和地址可能同时落在下一个搜索窗口内。
    for 尾段 in (
        "255.255.255.255:65535",
        "255.255.255.255:655350",
        "255.255.255.255:65535２",
        ". 192.0.2.1:655350",
        "1.2.3.4:80 1.2.3.4:123.4.5.6:8",
    ):
        _对照日志字段(["192.0.2.1:1234 ", "字" * 400, 尾段, " 文本 " * 128])


def _对照日志字段(片段):
    from ipaddress import IPv4Address

    地址模式 = r"(?<![0-9.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9.])"

    def 合法(地址):
        try:
            IPv4Address(地址)
        except ValueError:
            return False
        return True

    for 原文 in ("".join(片段), _重载文本("".join(片段))):
        assert 文本.文本_取网址(原文) == (
            re.findall(r"(?<![a-zA-Z0-9+.-])[a-zA-Z][a-zA-Z0-9+.-]*://\S+", 原文) or None
        )
        assert 文本.文本_取手机号码(原文) == (
            re.findall(r"(?<!\d)1[3-9][0-9]{9}(?!\d)", 原文) or None
        )
        assert 文本.文本_取电话号码(原文) == (
            re.findall(r"(?<!\d)[0-9]{3,4}[\s-]?[0-9]{7,8}(?!\d)", 原文) or None
        )
        assert 文本.文本_取IP地址(原文) == (
            [x for x in re.findall(地址模式, 原文) if 合法(x)] or None
        )
        端点 = re.findall(rf"({地址模式}):([0-9]{{1,5}})(?!\d)", 原文)
        assert 文本.文本_取IP跟端口(原文) == (
            [f"{ip}:{port}" for ip, port in 端点 if 合法(ip) and int(port) <= 65535] or None
        )


def _对照号码(原文):
    for 提取, 规则 in (
        (文本.文本_取电话号码, r"(?<!\d)[0-9]{3,4}[\s-]?[0-9]{7,8}(?!\d)"),
        (文本.文本_取QQ号码, r"(?<!\d)[1-9][0-9]{4,10}(?!\d)"),
        (文本.文本_取邮政编码, r"(?<!\d)[0-9]{6}(?!\d)"),
        (文本.文本_取身份证号码, r"(?<!\d)[1-9][0-9]{13,16}[0-9Xx](?![0-9Xx])"),
    ):
        assert 提取(原文) == (re.findall(规则, 原文) or None)


@given(
    st.lists(
        st.one_of(
            st.text("0123456789", min_size=1, max_size=21),
            st.sampled_from(["０", "١", "²", "X", "x", "\u3000", "-", "\n", "\t", "☎️", "文" * 90]),
        ),
        min_size=1,
        max_size=50,
    )
)
@example(["1234\u300012345678", "0" * 500, " 123456 ", "١13456 12345678901234X"])
def test_混合号码按原文核对分隔符和数字边界(片段):
    原文 = "订单🎁" * 100 + "".join(片段)
    _对照号码(原文)
    _对照号码(_重载文本(原文))


def test_分块查找号码不截断不重复():
    for 号码 in (
        "12345678901234567X",
        "123456",
        "0100\u300012345678",
        "010-1234567",
        "18900000000",
    ):
        for 偏移 in range(len(号码) + 1):
            _对照号码("汉" * (65536 - 偏移) + 号码 + " 123456 010-12345678")
    _对照号码("☎" + "000123 12345 123456789012345678 123-1234567\n" * 200)


def test_号码筛选区分区号与相邻数字串():
    前缀 = "订单明细" * 70
    for 区号 in ("010", "0210", "12345", "０10", "١010"):
        for 分隔 in ("", " ", "\n", "\u3000", "\x1c", "-", "?", "☎"):
            for 位数 in range(6, 14):
                _对照号码(前缀 + 区号 + 分隔 + "5" * 位数 + " 010-1234567")
    _对照号码(前缀 + "0" * 10000 + " 000001 1111111 01234567890 12345 12345678901234X")
    _对照号码("12345 0123456 123456 234567890123456 1234567890 " * 40)
    for 长度 in (256, 257, 1024, 1025):
        _对照号码("0" * (长度 - 20) + " 123456 010-12345678")


def test_IP端点先按候选分段再校验():
    # 被剔除的地址也会占用端口，不能拿该端口作为后面地址的首段。
    for 前缀 in ("", "说明 0.2.3.4:82 " * 60, "金额 2.35 货号 1134 " * 40, "。" * 512):
        for 样本 in (
            "999.1.2.3:4.5.6.7:80",
            "1.2.3.4:5.6.7.8:9",
            "a.1.2.3:1.2.3.4:99",
            "0.0.0.0:65536 1.2.3.4:00080 192.0.2.1:0000２",
            ".1.2.3.4 １1.2.3.4:9 01.2.3.4:1 3.4.5.6.7",
        ):
            _对照日志字段([前缀, 样本] * 2)


def test_格式校验返回原字符串且拒绝结尾换行():
    for 校验, 样本 in (
        (文本.正则匹配手机号码, "13900000000"),
        (文本.正则匹配邮箱, "张.李+收件@二级.示例.中国"),
        (文本.正则匹配身份证号码, "11010120001231001x"),
        (文本.正则匹配银行卡号, "1" + "0" * 22),
        (文本.正则匹配URL, "git+ssh://example.org/目录"),
        (文本.正则匹配用户名, "A_2"),
        (文本.正则匹配密码, "a_1B2_"),
    ):
        原文 = _重载文本(样本)
        assert 校验(原文) is 原文
        assert 校验(样本 + "\n") is None


@given(st.text("ab_9+-中１.ß", max_size=50), st.text("x_-.中ß", max_size=50))
@example("a.b." * 512 + "中", "x." * 512 + "中")
@example("a.b." * 512, "x." * 512 + "中")
def test_邮箱的点与分段不能相互替代(本地, 域名):
    邮箱 = 本地 + "@" + 域名
    预期 = re.fullmatch(r"[\w+-]+(?:\.[\w+-]+)*@[\w-]+(?:\.[\w-]+)+", 邮箱)
    assert 文本.正则匹配邮箱(邮箱) is (邮箱 if 预期 else None)


def test_全半角长文与逐码点转换一致():
    from pyefun.核心支持库.文本操作 import _全角表, _半角表

    ASCII全集 = "".join(map(chr, range(128)))
    全角全集 = ASCII全集.translate(_全角表)
    for 原文 in (
        "123456789012345",
        "1234567890123456",
        "2026-12-31 08:59:59",
        ASCII全集[:31],
        ASCII全集[:32],
        ASCII全集 * 512,
        "\r\n\x00\x7f" * 2048,
        "\r\n" + "Order 2026/12/31\n" * 512,
        "\n" * 16 + "A" * 4096,
        全角全集 * 512,
        "订货已收\n" * 2000,
        "　Ａb４ ./$\r\n中文" * 2048,
        ("😀\udfff" + 全角全集 + ASCII全集) * 256,
        "A" * 4095 + "３",
        "A" * 4096 + "３",
        "　" * 4096 + " ",
    ):
        for 转换, 表 in ((文本.到全角, _全角表), (文本.到半角, _半角表)):
            assert 转换(原文) == 原文.translate(表)
            assert 转换(_重载文本(原文)) == 原文.translate(表) + "!"


def test_到半角在不同长度和符号种类下都保留非目标字符():
    标准表 = {i: i - 0xFEE0 for i in range(0xFF01, 0xFF5F)} | {0x3000: 32}
    原样字符 = "".join(map(chr, range(128))) + "订单😀\ud800\uff00\uff5f"
    for 长度 in (511, 512, 513):
        for 种类 in (0, 1, 12, 13, 95):
            末段 = "".join(map(chr, 标准表))[:种类]
            原文 = 原样字符.ljust(长度 - 种类, "中") + 末段
            assert 文本.到半角(欲变换的文本=原文) == 原文.translate(标准表)
            成段 = ("订货" + 末段).ljust(长度 - 1, "A") + "Ｔ"
            assert 文本.到半角(成段) == 成段.translate(标准表)

    class 自定义文本(str):
        def translate(self, 表):
            assert 表 == 标准表
            return "自定义结果"

    assert 文本.到半角(自定义文本("Ａb" * 300)) == "自定义结果"
