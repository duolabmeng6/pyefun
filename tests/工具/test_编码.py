"""对照既有编码结果，检查边界和临时目录下的 ZIP 归档行为。"""

import binascii
import os
import zlib
from zipfile import ZipFile

import pytest

from pyefun import 编码解码 as 编码


@pytest.mark.parametrize("数据", ["", b"", "你好🍵", "123456798", b"123456798", b"\x00\xff"])
def test_编码往返(数据):
    预期 = 数据.encode() if isinstance(数据, str) else 数据
    assert 编码.base64解码(编码.base64编码(数据)) == 预期
    assert 编码.binary解码(编码.binary编码(数据)) == 预期
    assert 编码.gzip解压(编码.gzip压缩(预期, 0)) == 预期
    assert 编码.gzip解压(编码.gzip压缩(预期)) == 预期
    assert 编码.zlib解压(编码.zlib压缩(预期)) == 预期


def test_已知值():
    assert 编码.base64编码("123456798") == "MTIzNDU2Nzk4"
    assert 编码.binary编码("你好") == b"e4bda0e5a5bd"
    assert 编码.url编码("你好", "gbk") == "%C4%E3%BA%C3"
    assert 编码.url解码("%C4%E3%BA%C3", "gbk") == "你好"
    assert 编码.url编码("你好 /+") == "%E4%BD%A0%E5%A5%BD%20/%2B"
    assert 编码.url解码("%20/+") == " /+"
    assert 编码.zlib解压(bytes.fromhex("789c33343236313533b7b03400000b2c020e")) == b"1234567890"
    with pytest.raises(binascii.Error):
        编码.binary解码("x")
    with pytest.raises(zlib.error):
        编码.zlib解压(b"??")


def test_URL入口默认UTF8采用同一编解码规则(monkeypatch):
    from urllib.parse import quote

    from pyefun.编码解码 import url编码解码

    def 不重复转换(*args, **kwargs):
        pytest.fail("默认 UTF-8 不应逐个调用标准库的通用转换")

    原文 = "青梅+茶/a b\\123%20=仓库"
    转义 = quote(原文)
    monkeypatch.setattr(url编码解码, "quote", 不重复转换)
    monkeypatch.setattr(url编码解码, "unquote", 不重复转换)
    assert 编码.url编码(欲编码的文本=原文) == 转义
    assert 编码.url解码(url=转义) == 编码.url解码(转义.encode()) == 原文


def test_URL入口保留自选编码和原始异常():
    from urllib.parse import quote, unquote

    for 字符集 in ("utf-8", "UTF-8", "gbk", "utf-16-le"):
        路径 = quote("目录/发货单+1", encoding=字符集)
        assert 编码.url编码("目录/发货单+1", encoding=字符集) == 路径
        for 内容 in (路径, 路径.encode(), "%G1%00%f=", "中文%20\\x2B", b"%fd+\xff"):
            assert 编码.url解码(内容, encoding=字符集) == unquote(内容, encoding=字符集)
    with pytest.raises(UnicodeEncodeError):
        编码.url编码("\ud800")
    with pytest.raises(TypeError):
        编码.url编码(b"abc")
    with pytest.raises(LookupError):
        编码.url解码("%41", "no-such-encoding")


def test_目录和前缀(tmp_path):
    源 = tmp_path / "源"
    (源 / "空").mkdir(parents=True)
    (源 / "a").write_bytes(b"a")
    包 = 源 / "文件.zip"
    assert 编码.zip压缩2(包, 源)
    目标 = tmp_path / "目标"
    assert 编码.zip解压2(包, 目标, ["源/空/"])
    assert (目标 / "源/空").is_dir()
    assert not (目标 / "源/a").exists()
    assert 编码.zip解压(包, 目标) is None
    assert (目标 / "源/a").read_bytes() == b"a"
    assert not (目标 / "源/文件.zip").exists()
    assert 编码.zip压缩(包, 源 / "a")
    with ZipFile(包) as 压缩包:
        assert 压缩包.namelist() == ["a"]
    assert 编码.zip压缩(包, 包) is False
    assert 编码.zip压缩(包, 目标 / "不存在") is False


@pytest.mark.parametrize("名称", ["../其他", "/越界", "D:/路径", "a\\..\\越界"])
def test_无效名称(tmp_path, 名称):
    包 = tmp_path / "示例.zip"
    with ZipFile(包, "w") as 归档:
        归档.writestr(名称, "示例")
    assert 编码.zip解压2(包, tmp_path / "目标") is False
    assert not (tmp_path / "其他").exists()


@pytest.mark.skipif(os.name == "nt", reason="Windows 链接权限需单独配置")
def test_链接(tmp_path):
    源 = tmp_path / "源"
    源.mkdir()
    (源 / "a").write_bytes(b"123")
    (源 / "链接").symlink_to("a")
    包 = tmp_path / "示例.zip"
    assert 编码.zip压缩2(包, 源)
    目标 = tmp_path / "目标"
    assert 编码.zip解压2(包, 目标)
    assert (目标 / "源/链接").is_symlink()
    assert (目标 / "源/链接").read_bytes() == b"123"
    (源 / "坏链接").symlink_to("../../外部")
    assert 编码.zip压缩(包, 源)
    assert not 编码.zip解压2(包, tmp_path / "坏")
    assert not (tmp_path / "坏/源/坏链接").is_symlink()


def test_系统解压命令使用独立参数(monkeypatch, tmp_path):
    参数 = []
    monkeypatch.setattr("subprocess.run", lambda args, check: 参数.append((args, check)))
    包 = str(tmp_path / "带 空格.zip")
    编码.zip解压系统命令(包, "解压 位置")
    assert 参数 == [(["unzip", "-o", 包, "-d", "解压 位置"], True)]
