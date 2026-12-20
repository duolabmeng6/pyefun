"""检查写入故障后用户能读回的内容和目录中留下的文件。"""

import os
import shutil
import stat
from pathlib import Path
from zipfile import ZipFile

import pytest

from pyefun.文件 import 写到文件, 复制文件, 文件_保存, 文件_写出
from pyefun.编码解码 import zip压缩, zip压缩2


@pytest.mark.parametrize("末尾", ["/", "/.", "/.."])
def test_不能把带目录后缀的路径当作文件覆盖(tmp_path, 末尾):
    源, 目标 = tmp_path / "源数据", tmp_path / "报告.zip"
    源.write_bytes(b"new")
    目标.write_bytes(b"old")
    路径 = str(目标) + 末尾
    assert 写到文件(路径, b"new") is False
    assert 复制文件(源, 路径) is False
    assert zip压缩(路径, 源) is False
    assert zip压缩2(路径, 源) is False
    assert 目标.read_bytes() == b"old"
    assert set(tmp_path.iterdir()) == {源, 目标}


@pytest.mark.parametrize("写入", [写到文件, 文件_写出, 文件_保存])
@pytest.mark.parametrize("已有", [True, False])
def test_替换被拒绝时没有半成品(tmp_path, monkeypatch, 写入, 已有):
    文件 = tmp_path / "报告.txt"
    if 已有:
        文件.write_bytes(b"old")

    def 拒绝替换(来源, 目标):
        assert Path(来源).read_bytes() == b"new"
        raise PermissionError("文件正忙")

    monkeypatch.setattr(os, "replace", 拒绝替换)
    assert 写入(文件, b"new") is False
    assert list(tmp_path.iterdir()) == ([文件] if 已有 else [])
    if 已有:
        assert 文件.read_bytes() == b"old"


def test_复制中断与同一文件(tmp_path, monkeypatch):
    源, 目标 = tmp_path / "源", tmp_path / "目标"
    源.write_bytes(b"new")
    目标.write_bytes(b"old")
    assert 复制文件(源, 源) is False

    def 复制一部分(源, 输出):
        Path(输出).write_bytes(b"n")
        raise OSError("写入中断")

    monkeypatch.setattr(shutil, "copyfile", 复制一部分)
    assert 复制文件(源, 目标) is False
    assert 源.read_bytes() == b"new" and 目标.read_bytes() == b"old"
    assert set(tmp_path.iterdir()) == {源, 目标}


@pytest.mark.parametrize("压缩", [zip压缩, zip压缩2])
def test_归档保留旧包且不把新旧包打入自身(tmp_path, monkeypatch, 压缩):
    文件, 包 = tmp_path / "数据", tmp_path / "结果.zip"
    文件.write_bytes(b"old")
    assert 压缩(包, tmp_path)
    assert 压缩(包, tmp_path)
    with ZipFile(包) as 归档:
        目录项 = [f"{tmp_path.name}/"] if 压缩 is zip压缩2 else []
        assert 归档.namelist() == [*目录项, f"{tmp_path.name}/数据"]
    原包 = 包.read_bytes()
    文件.write_bytes(b"new")
    写入 = ZipFile.write

    def 写入后失败(self, *args, **kwargs):
        写入(self, *args, **kwargs)
        raise OSError("磁盘空间不足")

    monkeypatch.setattr(ZipFile, "write", 写入后失败)
    assert 压缩(包, tmp_path) is False
    assert 包.read_bytes() == 原包
    assert set(tmp_path.iterdir()) == {文件, 包}


def test_不替换目录或设备(tmp_path):
    assert 写到文件(tmp_path, "新") is False
    assert tmp_path.is_dir()
    assert 写到文件(os.devnull, b"data")


@pytest.mark.skipif(os.name == "nt", reason="Windows 链接权限和模式位规则不同")
def test_保留权限和符号链接而硬链接只替换所选路径(tmp_path):
    原件, 别名, 链接 = tmp_path / "原件", tmp_path / "别名", tmp_path / "链接"
    原件.write_bytes(b"old")
    原件.chmod(0o640)
    别名.hardlink_to(原件)
    链接.symlink_to(原件.name)
    assert 复制文件(原件, 链接) is False
    assert 复制文件(原件, 别名) is False
    assert 写到文件(链接, b"new")
    assert 链接.is_symlink() and 原件.read_bytes() == b"new"
    assert stat.S_IMODE(原件.stat().st_mode) == 0o640
    assert 别名.read_bytes() == b"old"


@pytest.mark.skipif(os.name == "nt", reason="Windows 创建符号链接需要额外权限")
@pytest.mark.parametrize("指向", ["原件/", "缺失/../原件", "缺失/../新文件", "新文件/.", "链接"])
def test_无效链接不能被化简成另一个可写路径(tmp_path, 指向):
    原件, 链接 = tmp_path / "原件", tmp_path / "链接"
    原件.write_bytes(b"old")
    链接.symlink_to(指向)
    assert 写到文件(链接, b"new") is False
    assert 原件.read_bytes() == b"old" and 链接.is_symlink()
    assert set(tmp_path.iterdir()) == {原件, 链接}


@pytest.mark.skipif(os.name == "nt", reason="Windows 创建符号链接需要额外权限")
def test_经多层相对链接首次创建目标文件(tmp_path):
    目录, 链接 = tmp_path / "子目录", tmp_path / "入口"
    目录.mkdir()
    (目录 / "中转").symlink_to("../新文件")
    链接.symlink_to("子目录/中转")
    assert 写到文件(链接, b"new")
    assert (tmp_path / "新文件").read_bytes() == b"new"
    assert 链接.is_symlink() and (目录 / "中转").is_symlink()


def test_没有写权限不能借助目录替换文件(tmp_path, monkeypatch):
    文件 = tmp_path / "只读.txt"
    文件.write_bytes(b"old")
    monkeypatch.setattr(os, "access", lambda *args: False)
    assert 写到文件(文件, b"new") is False
    assert 文件.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [文件]
