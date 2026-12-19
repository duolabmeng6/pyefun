"""从文件回归记录提取读写、枚举和路径的不变量。每个例子各用一个独立临时目录。"""

import io
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun.核心支持库 import 公用函数, 磁盘操作, 系统处理

文本 = st.text(max_size=32)
标量 = st.one_of(st.none(), st.booleans(), st.integers(), 文本)
结构 = st.one_of(st.lists(标量, max_size=6), st.dictionaries(文本, 标量, max_size=6))
片段 = st.text(alphabet="中文夹文件0123abc_", min_size=1, max_size=8)


@given(st.one_of(文本, st.binary(max_size=512), 结构), st.lists(片段, max_size=3))
@example(b"", [])
@example("", ["子目录"])
@example("中文\n", [])
@example({"文件": [None, "甲\n乙"]}, ["中文"])
@example([], [])
@example(["中文", 3], [])
def test_创建和覆盖保留全部内容且等值保存不重写(内容, 目录):
    """647271e、1a72ea1、e375fb3 先转为字节再覆盖，9fa6ab1 处理空文件与重复保存。"""
    with TemporaryDirectory() as 临时:
        路径 = Path(临时, *目录, "记录")
        assert 磁盘操作.文件_保存(路径, 内容)
        assert 路径.is_file()
        if isinstance(内容, (dict, list)):
            assert json.loads(路径.read_bytes()) == 内容
            预期 = json.dumps(内容).encode()
        else:
            预期 = 内容.encode() if isinstance(内容, str) else 内容
        assert 路径.read_bytes() == 预期

        # 旧版直接把非字节数据交给二进制文件，报错时原有内容已被截断。
        路径.write_bytes(预期 + b"old")
        assert 磁盘操作.写到文件(路径, 内容) is True
        assert 路径.read_bytes() == 预期
        os.utime(路径, (1600000000, 1600000000))
        原时间 = 路径.stat().st_mtime_ns
        assert 磁盘操作.文件_保存(路径, 预期)
        assert 磁盘操作.文件_保存(路径, 内容)
        assert 路径.stat().st_mtime_ns == 原时间


@settings(max_examples=25)
@given(
    st.sampled_from([0, 1, 262143, 262144, 262145, 524288]),
    st.binary(max_size=4),
    st.binary(max_size=4),
)
@example(262144, b"", b"x")
@example(262144, b"x", b"")
@example(524288, b"", b"")
@example(262143, b"x", b"y")
def test_保存严格比较共同前缀之后的内容和文件结尾(长度, 旧尾, 新尾):
    """跨块相等、末字节不同、追加和截短都要与完整字节比较等价。"""
    with TemporaryDirectory() as 临时:
        路径 = Path(临时, "前缀")
        前缀 = b"p" * 长度
        路径.write_bytes(前缀 + 旧尾)
        os.utime(路径, (1600000000, 1600000000))
        原时间 = 路径.stat().st_mtime_ns
        assert 磁盘操作.文件_保存(路径, 前缀 + 新尾)
        assert 路径.read_bytes() == 前缀 + 新尾
        assert (路径.stat().st_mtime_ns == 原时间) == (旧尾 == 新尾)


@given(st.binary(max_size=128), st.sampled_from([None, 1, [b"x"], {"x": b""}]))
def test_转换失败不截断已有文件(原文, 非法输入):
    """9fa6ab1：即使内容无法编码，已有数据也不能被清空。"""
    with TemporaryDirectory() as 临时, patch.object(公用函数, "异常显示信息", 0):
        路径 = Path(临时, "原文件")
        路径.write_bytes(原文)
        assert 磁盘操作.写到文件(路径, 非法输入) is False
        assert 路径.read_bytes() == 原文


@settings(max_examples=40)
@given(
    片段,
    st.lists(
        st.tuples(st.integers(0, 3), st.sampled_from([".jpg", ".jpg.bak", ".JPG", ""])), max_size=12
    ),
    st.sampled_from(["", ".jpg", ".JPG", "夹", "0", ".bak"]),
)
@example("长目录名", [], "")
@example("夹", [(0, ".jpg"), (0, ".JPG")], ".jpg")
def test_枚举只依赖真实目录项不依赖路径长度(根名, 文件描述, 模式):
    """b6c25ba：文件数独立于路径长度，递归结果恰好包含每个普通文件一次。"""
    with TemporaryDirectory() as 临时:
        根 = Path(临时, 根名)
        根.mkdir()
        文件集合, 目录集合 = set(), set()
        for 编号, (深度, 后缀) in enumerate(文件描述):
            目录 = 根
            for _ in range(深度):
                目录 /= "夹"
                目录.mkdir(exist_ok=True)
                目录集合.add(目录)
            文件 = 目录 / f"文件{编号}{后缀}"
            文件.touch()
            文件集合.add(文件)
        全部 = 磁盘操作.文件_递归获取所有文件(str(根))
        assert sorted(全部) == sorted(map(str, 文件集合))
        for 递归 in (True, False):
            文件 = 磁盘操作.文件_枚举(根, 模式, 递归)
            目录 = 磁盘操作.目录_枚举(根, 递归)
            assert sorted(文件) == sorted(
                str(x) for x in 文件集合 if (递归 or x.parent == 根) and 模式 in x.name
            )
            assert sorted(目录) == sorted(str(x) for x in 目录集合 if 递归 or x.parent == 根)


@given(
    片段,
    st.lists(st.sampled_from([".", "..", "目录", "c", ""]), max_size=8),
    st.sampled_from(["/", "\\", "//", "/\\"]),
)
def test_路径优化幂等并保留文件名与扩展名(根名, 组成, 分隔符):
    路径 = 分隔符.join([根名, *组成, "文件.tar.gz"])
    规范 = 磁盘操作.路径优化(路径)
    assert 磁盘操作.路径优化(规范) == 规范
    assert 规范 == os.path.normpath(os.path.join(根名, *组成, "文件.tar.gz"))
    assert 磁盘操作.文件_取文件名(规范, False) + 磁盘操作.文件_路径取扩展名(规范) == "文件.tar.gz"
    assert 磁盘操作.文件_取扩展名(规范) == "gz"


@given(片段, 片段)
def test_打包程序目录和资源目录互不替代(入口名, 资源名):
    """8d05313：运行目录由入口决定，资源路径使用独立解包目录。"""
    with TemporaryDirectory() as 临时:
        目录 = Path(临时).resolve()
        with (
            patch.object(sys, "frozen", True, create=True),
            patch.object(sys, "argv", [str(目录 / 入口名)]),
            patch.object(sys, "_MEIPASS", str(目录 / "资源"), create=True),
        ):
            assert 系统处理.是否为PyInstaller编译后环境()
            assert 磁盘操作.取运行目录() == str(目录)
            assert 磁盘操作.取资源文件路径(资源名) == str(目录 / "资源" / 资源名)


@given(文本)
def test_重定向流保留已有内容且未抛出异常也可翻译(消息):
    """9fa6ab1：不 detach 不支持重配置的流，不要求存在正在处理的异常。"""
    with (
        io.StringIO(消息) as 输出,
        patch.object(sys, "stdout", 输出),
        patch.object(sys, "stderr", 输出),
    ):
        系统处理.控制台_设置编码为UTF8()
        assert sys.stdout is sys.stderr is 输出
        assert 输出.getvalue() == 消息
    assert 公用函数.报错信息(ValueError(消息)) == ["ValueError：" + 消息]


@given(文本, st.lists(st.booleans(), max_size=7))
@example("", [])
@example("你好\n\0", [False, True, True])
def test_写出到目标且按输入顺序返回首个存在项(内容, 存在列表):
    """ccf40a5、e430c5f：按文件名写入和解码原文，按传入路径顺序查找。"""
    with TemporaryDirectory() as 临时:
        路径列表 = [Path(临时, f"目录{i}", "内容") for i in range(len(存在列表))]
        for 路径, 存在 in zip(路径列表, 存在列表, strict=True):
            if 存在:
                assert 磁盘操作.文件_写出(路径, 内容)
                assert 路径.read_bytes() == 内容.encode()
                assert 磁盘操作.读入文本(路径) == 内容
            else:
                assert 磁盘操作.读入文本(路径) == ""
        结果 = 磁盘操作.文件从列表中选取存在的文件路径(iter(路径列表))
        if any(存在列表):
            assert 结果 is 路径列表[存在列表.index(True)]
        else:
            assert 结果 == ""


@settings(max_examples=10)
@given(片段)
def test_目录链接只列出一次且不跟随循环(名称):
    """通过目录链接回到父目录不会递归重复文件，损坏的链接不算普通文件。"""
    with TemporaryDirectory() as 临时:
        根 = Path(临时)
        目录 = 根 / 名称
        目录.mkdir()
        文件 = 目录 / "数据"
        文件.touch()
        回环 = 目录 / "返回"
        try:
            回环.symlink_to(根, target_is_directory=True)
            (目录 / "失效").symlink_to("失效")
        except (NotImplementedError, OSError):
            import pytest

            pytest.skip("当前平台或用户无法创建符号链接")
        assert 磁盘操作.目录_枚举(根) == [str(目录), str(回环)]
        assert 磁盘操作.文件_递归获取所有文件(根) == [str(文件)]
