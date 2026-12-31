"""在独立目录验证文件操作之间的不变量。权限与进程根目录的变更仅验证参数转发。"""

import os
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun.核心支持库 import 磁盘操作 as 磁盘

名称 = st.text("中英文件夹0123abc_", min_size=1, max_size=8)


@given(名称, st.binary(max_size=256))
@settings(max_examples=25)
def test_覆盖复制保留源文件且移动改名只改变路径(名, 内容):
    with TemporaryDirectory() as 临时, chdir(临时):
        assert 磁盘.创建目录("源") and 磁盘.改变目录("源")
        assert 磁盘.创建目录("归档", False) and 磁盘.文件_是否为目录("归档")
        源, 副本 = Path("原" + 名), Path("副" + 名)
        源.write_bytes(内容)
        副本.write_bytes(内容 + b"x")
        assert 磁盘.复制文件(源, 副本) and 副本.read_bytes() == 内容
        assert 磁盘.移动文件(副本, "归档") and not 副本.exists()
        for 更名, 前缀 in ((磁盘.文件更名, "新"), (磁盘.文件_更名, "终")):
            旧 = Path("归档", 副本.name)
            副本 = 旧.with_name(前缀 + 名)
            assert 更名(旧, 副本) and not 旧.exists() and 副本.read_bytes() == 内容
        assert 磁盘.文件_删除(副本) and 磁盘.删除目录("归档")
        assert 源.read_bytes() == 内容 and 磁盘.删除文件(源)
        assert 磁盘.文件_目录文件列表() == []


@given(名称, st.lists(st.text(max_size=40), min_size=1, max_size=5))
@example("日志", ["", "甲\r\n乙\n", "\0"])
@settings(max_examples=25)
def test_追加逐行转换系统换行且目录副本独立(名, 行):
    with TemporaryDirectory() as 临时:
        源, 副本 = Path(临时, "源"), Path(临时, "副本")
        文件 = 源 / 名 / "内容"
        for 文本 in 行:
            assert 磁盘.文件_追加文本(文件, 文本)
        预期 = "".join(文本 + "\n" for 文本 in 行).replace("\n", os.linesep).encode()
        assert 磁盘.文件_取文件大小(文件) == len(预期)
        assert 磁盘.取文件访问时间(文件) == 文件.stat().st_atime
        assert 磁盘.复制目录(源, 副本) and 磁盘.删除目录(源, 递归删除=True)
        assert not 源.exists() and (副本 / 名 / "内容").read_bytes() == 预期


@given(st.integers(0, 1024**2), st.integers(0, 4096))
@example(0, 1000)
@example(5243, 1000)
@settings(max_examples=25)
def test_目录总大小先累加再按舍入后的兆字节切换单位(零头, 整兆):
    with TemporaryDirectory() as 临时:
        根 = Path(临时)
        assert 磁盘.创建目录(根 / "子" / "空")
        (根 / "甲").write_bytes(b"x" * 零头)
        (根 / "子" / "乙").touch()
        树 = 磁盘.文件_遍历子目录(根)
        assert sorted(名 for _, _, 文件 in 树 for 名 in 文件) == ["乙", "甲"]
        assert 磁盘.目录_取文件夹大小(根) == f"{round(零头 / 2**20, 2)}-MB"
        兆 = round(整兆 + 零头 / 2**20, 2)
        预期 = f"{round(兆 / 1024, 2)}-GB" if 兆 > 1000 else f"{兆}-MB"
        大小 = {"甲": 零头, "乙": 整兆 * 2**20}
        with patch("os.path.getsize", side_effect=lambda p: 大小[Path(p).name]):
            assert 磁盘.目录_取文件夹大小(根) == 预期


@given(名称, 名称, st.sampled_from(["/", "\\", "//", "/\\"]))
def test_消去冗余路径后按父目录及文件名合并还原(目录, 文件名, 分隔):
    相对 = 分隔.join([目录, ".", "子", "..", 文件名])
    assert not 磁盘.文件_是否为绝对路径(相对)
    绝对 = 磁盘.路径_合并(Path.cwd(), 磁盘.路径优化(相对))
    assert 磁盘.文件_是否为绝对路径(绝对)
    父 = 磁盘.文件_取目录(绝对)
    assert 父 == 磁盘.文件_取父目录(绝对) == str(Path.cwd() / 目录)
    assert 磁盘.路径_取目录名(父) == 目录
    assert 绝对 == 磁盘.路径_合并(父, 文件名) == 磁盘.路径_合并("旧", 绝对)


@given(名称, st.integers(0, 0o777), st.integers(0, 7))
def test_权限判断遵循当前平台且变更命令原样传入参数(名, 模式, 权限):
    with TemporaryDirectory() as 临时:
        文件 = Path(临时, 名)
        for 存在 in (False, True):
            if 存在:
                文件.touch()
            assert 磁盘.文件_检查权限(文件, 权限) == os.access(文件, 权限)
        模拟 = SimpleNamespace(chmod=Mock(), chroot=Mock())
        with patch.object(磁盘, "os", 模拟):
            磁盘.文件_修改权限(文件, 模式)
            模拟.chmod.assert_called_once_with(文件, 模式)
            assert 磁盘.改变当前进程目录(文件.parent)
            模拟.chroot.assert_called_once_with(文件.parent)
            del 模拟.chroot
            assert not 磁盘.改变当前进程目录(文件.parent)


@given(st.text("a.b中 １🚚/\\:\0", max_size=200))
@example("归档.v2/.配置")
@example("归档.v2/..订单.tar.gz")
@example("目录/...末尾.")
@example(".../...")
@example("目录.txt/")
@example("目录.txt/.配置")
@example("目录.txt/..配置")
@example(".环境/生产/.env")
@example("文件夹/.旧版.备份/")
@example("归档/清单..")
@example(r"\\服务器\共享\记录.tar.gz")
@example(r"C:.配置")
def test_文件名和最后一段扩展名按照系统路径拆分(路径):
    末段 = os.path.basename(路径)
    assert 磁盘.路径_取目录名(路径) == 末段
    assert 磁盘.文件_取文件名(路径) == 末段
    assert 磁盘.文件_取文件名(路径, False) == os.path.splitext(末段)[0]
    后缀 = os.path.splitext(路径)[1]
    assert 磁盘.文件_路径取扩展名(路径) == 后缀
    assert 磁盘.文件_取扩展名(路径) == 后缀.removeprefix(".")


def test_路径对象只解析一次且保留字节串结果():
    class 路径对象:
        次数 = 0

        def __fspath__(self):
            self.次数 += 1
            return "归档/..订单.tar.gz"

    路径 = 路径对象()
    assert 磁盘.文件_取文件名(路径, 是否需要拓展名=False) == "..订单.tar"
    assert 路径.次数 == 1
    assert 磁盘.文件_取文件名(b"file.tar.gz", False) == b"file.tar"
    assert 磁盘.文件_路径取扩展名(路径) == ".gz"
    assert 路径.次数 == 2
    assert 磁盘.文件_路径取扩展名(b"file.tar.gz") == b".gz"


def test_文件名保留字符串子类的切片语义():
    class 自定义(str):
        def __getitem__(self, 键):
            if isinstance(键, slice):
                return "目录.夹/记录"
            return super().__getitem__(键)

    路径 = 自定义("记录")
    末段 = os.path.basename(路径)
    assert 磁盘.文件_取文件名(路径, False) == os.path.splitext(末段)[0]
    assert 磁盘.文件_路径取扩展名(路径) == os.path.splitext(路径)[1]
