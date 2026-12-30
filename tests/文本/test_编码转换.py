"""文本、二进制和进制转换的成功与失败路径。"""

import hashlib
import sys

import pytest

from pyefun.核心支持库 import 编码转换 as 编码


def test_显式转码保留换行(monkeypatch):
    monkeypatch.setitem(sys.modules, "chardet", None)
    原文 = "中文\r\n测试"
    assert 编码.文本编码转换(原文.encode(), "utf-8", "gbk") == 原文.encode("gbk")
    assert 编码.文本编码转换(原文, "", "utf-8") == 原文.encode()
    assert 编码.文本编码转换(b"\xff", "utf-8", "utf-8") == "�".encode()
    with pytest.raises(LookupError):
        编码.文本编码转换(b"abc", "unknown-encoding", "gbk")
    with pytest.raises(UnicodeEncodeError):
        编码.文本编码转换("中文", "", "ascii")
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[text\]"):
        编码.编码_检查(bytes=b"abc")


def test_检测与自动转码(monkeypatch):
    chardet = pytest.importorskip("chardet")
    原文 = "大家好我是gbk编码你好aaaa"
    assert 编码.编码_检查(原文.encode()).lower() == "utf-8"
    assert 编码.文本编码转换(原文.encode(), "", "gbk") == 原文.encode("gbk")
    assert 编码.文本编码转换(原文.encode(), "", "utf-8") == 原文.encode()
    assert 编码.文本编码转换(原文.encode("gbk"), "", "utf-8") == 原文.encode()
    monkeypatch.setattr(chardet, "detect", lambda _: {"encoding": None})
    assert 编码.编码_检查(b"?") == "unknown"
    assert 编码.文本编码转换(b"?", "", "utf-16") == b"?"


def test_中文编码与转义():
    assert 编码.编码_UTF8编码("你") == b"\xe4\xbd\xa0"
    assert 编码.编码_UTF8解码(b"\xe4\xbd\xa0") == "你"
    assert 编码.编码_GBK编码("你") == b"\xc4\xe3"
    assert 编码.编码_GBK解码(b"\xc4\xe3") == "你"
    assert 编码.编码_URL编码("你 /+") == "%E4%BD%A0%20/%2B"
    assert 编码.编码_URL解码("%E4%BD%A0%20/+") == "你 /+"
    assert 编码.编码_ANSI到USC2("你") == r"'\u4f60'"
    assert 编码.编码_USC2到ANSI(r"\u4f60好") == "你好"


def test_base64文本与二进制():
    assert 编码.编码_BASE64编码("你") == "5L2g"
    assert 编码.编码_BASE64解码("5L2g") == "你"
    assert 编码.编码_BASE64编码(b"\xff") == "/w=="
    assert 编码.编码_BASE64解码(b"/w==", 返回字节集=True) == b"\xff"


def test_标准摘要与校验值():
    assert 编码.加密_MD5("abc") == "900150983cd24fb0d6963f7d28e17f72"
    assert (
        编码.加密_HmacSHA256(key="key", 内容="message")
        == "bp7ym3X//Ft6uuUn1Y/a2y/kLnIZARl2kXNDBl9Y7Uo="
    )
    assert 编码.加密_CRC32("123456789") == 0xCBF43926
    for 方式, 名称 in enumerate(("sha1", "sha224", "sha256", "sha384", "sha512")):
        assert 编码.加密_SHA(123, 方式) == hashlib.new(名称, b"123").hexdigest()
    for 方式, 名称 in enumerate(("sha3_224", "sha3_256", "sha3_384", "sha3_512")):
        assert 编码.加密_SHA3("中文", 方式) == hashlib.new(名称, "中文".encode()).hexdigest()


def test_进制转换():
    assert 编码.进制_十到二(10) == "0b1010"
    assert 编码.进制_二到十("1010") == 10
    assert 编码.进制_十到八(63) == "0o77"
    assert 编码.进制_八到十("0o77") == 63
    assert 编码.进制_十到十六(十进制长整数=-255) == "-0xff"
    assert 编码.进制_十六到十("-ff") == -255


def test_旧接口失败返回假():
    assert 编码.编码_UTF8解码(b"\xff") is False
    assert 编码.编码_GBK编码("🙂") is False
    assert 编码.编码_BASE64解码("/w==") is False
    assert 编码.进制_二到十("2") is False
    assert 编码.加密_SHA("abc", -1) is False
    assert 编码.加密_SHA3("abc", 4) is False


@pytest.mark.parametrize("依赖", ["chardet", "pypinyin"])
def test_依赖内部缺少模块时保留原异常(monkeypatch, 依赖):
    import builtins

    from pyefun.核心易函数支持库.文本操作实用函数 import 文本_汉字转拼音

    原导入 = builtins.__import__

    def 模拟导入(name, *args, **kwargs):
        if name == 依赖:
            raise ModuleNotFoundError("missing_inner_package", name="missing_inner_package")
        return 原导入(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", 模拟导入)
    with pytest.raises(ModuleNotFoundError, match="missing_inner_package"):
        if 依赖 == "chardet":
            编码.编码_检查(b"abc")
        else:
            文本_汉字转拼音("拼音")


@pytest.mark.parametrize(
    "内容",
    [
        "/:?#@[]+~.-_=&%",
        "订单/上海仓/气温 -2°C/🎧.txt",
        "中文" * 500,
        b"\xff\x00+/\xe4\xbd\xa0",
        b"d" * 63 + b"?",
        b"d" * 64 + b"?",
        "https://example.test/目录 1/商品.png?a=1&b=中文" * 400,
        ("a" * 50 + "\0 +%/😀") * 200,
        "/a" * 500,
        "/中文123/abc?" * 80,
        "ab/c%7E%2b%5c%78%32%30",
        r"原样\n\x20%20路径",
        r"\123%25%5Cn+%FF",
        "%20尾%2%gg%2B%",
        "%00%FF%E4%BD%A0%F0%9F%8E%A7",
        bytes(range(256)),
        b"\xe4%BD%A0%ff/\x00",
        b"%25%5c%0A%%20%2",
        b"a\\n%2f%FF",
    ],
)
def test_URL编解码与标准库逐字一致(内容):
    from urllib.parse import quote, unquote

    转义 = 编码.编码_URL编码(内容)
    assert 转义 == quote(内容)
    assert 编码.编码_URL解码(内容) == unquote(内容)
    assert 编码.编码_URL解码(转义) == unquote(转义)


def test_URL字节表与大小写转义():
    from urllib.parse import quote, unquote

    for 数 in range(256):
        字节 = bytes([数])
        assert 编码.编码_URL编码(字节) == quote(字节)
        for 码 in (f"%{数:02x}", f"%{数:02X}"):
            assert 编码.编码_URL解码(码) == 编码.编码_URL解码(码.encode()) == unquote(码)


def test_URL长路径的少量转义只编码一次():
    from urllib.parse import quote

    目录 = "abc/2026/" * 200
    for 后缀 in ("空 格+%20%2f", "%%% /%25", "?#&=\0", "📦.txt"):
        路径 = 目录 + 后缀
        assert 编码.编码_URL编码(路径) == 编码.编码_URL编码(路径.encode()) == quote(路径)
    for 后缀 in (b"\x00\xfe/\xff%", b" " * 128 + b"?", bytes(range(16)), bytes(range(17))):
        路径字节 = 目录.encode() + 后缀
        assert 编码.编码_URL编码(路径字节) == quote(路径字节)


def test_URL长路径保留原文和畸形转义():
    from urllib.parse import unquote

    前缀 = "/%e4%B8%Ad+%20/%F0%9F%8E%A7" * 96
    for 后缀 in (
        "%00%FF%25%3D%0D%0A%5C",
        "?q=a=41&n=2+3",
        "%\n%41%\r\n%42%\r%43",
        "%0%2G%%20%3",
        "%\x00f%",
        r"\x20%20",
        "中%FF",
    ):
        路径 = 前缀 + 后缀
        assert 编码.编码_URL解码(路径) == unquote(路径)
        assert 编码.编码_URL解码(路径.encode()) == unquote(路径.encode())
    assert 编码.编码_URL解码(前缀.encode() + b"\xe4%B8%AD") == unquote(前缀) + "中"


def test_URL混合中文和反斜杠直接解码(monkeypatch):
    from urllib.parse import unquote

    def 不再分段解码(内容):
        pytest.fail("有效的混排路径不应退回逐段解码")

    monkeypatch.setattr(编码.parse, "unquote", 不再分段解码)
    for 次数 in (1, 128):
        路径 = r"上海仓\n\x20\123\%25\%5c\%20?货号=41&q=%E4%B8%AD+" * 次数
        assert 编码.编码_URL解码(路径) == unquote(路径)
        assert 编码.编码_URL解码(路径.encode()) == unquote(路径.encode())


def test_URL等号和反斜杠不能改变转义含义():
    from urllib.parse import unquote

    for 后缀 in ("%%=41", "%=41", "=3D=20==", "%a=F", r"\x41\n%%41", "%ab\ud800%ba"):
        for 路径 in (后缀, "中文=%25%3D+" * 512 + 后缀):
            assert 编码.编码_URL解码(路径) == unquote(路径)


def test_URL解码保留空字节和跨长度边界的转义():
    from urllib.parse import unquote

    路径 = "%41" * 12 + "x" * 4096 + "%2F" * 12
    assert 编码.编码_URL解码(路径) == 编码.编码_URL解码(路径.encode()) == unquote(路径)
    for 长度 in (64, 511, 512, 513, 1023, 1024, 1025, 2047, 2048):
        for 结尾 in ("%E4%B8%AD", "\x00%00+%FF", "%0\x00%25%", "%20%2", "=41%\r\n"):
            前缀 = "%41" * ((长度 - len(结尾)) // 3)
            路径 = 前缀.ljust(长度 - len(结尾), "/") + 结尾
            assert 编码.编码_URL解码(路径) == 编码.编码_URL解码(路径.encode()) == unquote(路径)


def test_URL长路径中转义分布不均时仍解码全文():
    from urllib.parse import quote, unquote

    密集 = quote("仓库/确认收货 " * 96)
    空段 = "a" * 1400
    for 路径 in (
        "%20" * 9 + 空段 + "%2B" * 9,
        空段 + 密集 + "%00%2f+%E4%B8%AD",
        密集 + 空段 * 6 + "%FF%00%",
        空段 + "%E4%B8%AD%25%5C%2" + 空段,
        "name=" + 密集 + "&q=%zz+%20",
    ):
        assert 编码.编码_URL解码(路径) == unquote(路径)
        assert 编码.编码_URL解码(路径.encode()) == unquote(路径)


def test_URL保留孤立代理码点与子类行为():
    class 自定义文本(str):
        def encode(self, *args, **kwargs):
            return b"other!"

    assert 编码.编码_URL解码("%20\ud800") == " \ud800"
    assert 编码.编码_URL编码("\ud800") is False
    assert 编码.编码_URL编码(自定义文本("a b")) == "other%21"
    assert 编码.编码_URL编码(bytearray(b"ab c")) == "ab%20c"
