"""临时目录中的文件接口、系统差异和失败语义。"""

import json
import os
import stat
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import Mock

import pytest

from pyefun.核心支持库 import 公用函数
from pyefun.核心支持库 import 磁盘操作 as 磁盘


def test_磁盘旧入口按名称排序并复用文件领域的函数():
    from pyefun import 文件

    assert 磁盘.__all__ == sorted(文件.__all__)
    assert 磁盘.__all__ is not 文件.__all__
    for 名称 in 磁盘.__all__:
        assert getattr(磁盘, 名称) is getattr(文件, 名称)


@pytest.fixture(autouse=True)
def 隔离工作目录(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(公用函数, "异常显示信息", 0)


def test_工作目录和打包环境(tmp_path, monkeypatch):
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    assert 磁盘.取当前目录() == str(tmp_path.resolve())
    assert 磁盘.取运行目录() == sys.path[0]
    assert 磁盘.取资源文件路径(relative_path="图片.png") == str(tmp_path.resolve() / "图片.png")
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "资源"), raising=False)
    monkeypatch.setattr(sys, "frozen", True)
    monkeypatch.setattr(sys, "argv", [str(tmp_path / "程序")])
    assert 磁盘.取资源文件路径("数据") == str(tmp_path / "资源" / "数据")
    assert 磁盘.取运行目录() == str(tmp_path.resolve())
    assert not 磁盘.改变目录("缺失")
    assert 磁盘.创建目录("已有") and 磁盘.改变目录("已有")
    assert 磁盘.取当前目录() == str(tmp_path.resolve() / "已有")


def test_改变进程根目录仅模拟(tmp_path, monkeypatch):
    假切换 = Mock()
    monkeypatch.setattr(os, "chroot", 假切换, raising=False)
    assert 磁盘.改变当前进程目录(tmp_path)
    假切换.assert_called_once_with(tmp_path)
    假切换.side_effect = PermissionError
    assert not 磁盘.改变当前进程目录(tmp_path)
    monkeypatch.delattr(os, "chroot")
    assert not 磁盘.改变当前进程目录(tmp_path)


def test_目录创建不修改权限掩码(tmp_path, monkeypatch):
    掩码 = Mock()
    monkeypatch.setattr(os, "umask", 掩码)
    路径 = tmp_path / "甲" / "乙"
    assert not 磁盘.创建目录(路径, 自动创建目录=False)
    assert 磁盘.创建目录(路径)
    assert 路径.is_dir() and 磁盘.创建目录(路径, False)
    assert 磁盘.创建目录(路径 / "新", False)
    assert 磁盘.创建目录(路径)
    (路径 / "文件").touch()
    assert not 磁盘.创建目录(路径 / "文件")
    掩码.assert_not_called()


def test_复制移动更名和删除(tmp_path):
    源 = tmp_path / "目录"
    源.mkdir()
    文件 = 源 / "原文"
    文件.write_bytes(b"abc")
    assert 磁盘.复制文件(被复制的文件名=文件, 复制到的文件名="副本")
    assert 磁盘.读入文件("副本") == b"abc"
    assert not 磁盘.复制文件(文件, "不存在/副本")
    assert 磁盘.复制目录(源, "拷贝")
    assert not 磁盘.复制目录(源, 源 / "自身")
    assert not 磁盘.复制目录(源, "拷贝")
    assert 磁盘.读入文件("拷贝/原文") == b"abc"
    assert 磁盘.移动文件("副本", 源)
    assert not 磁盘.移动文件("副本", "不存在")
    assert 磁盘.文件更名(源 / "副本", "新文件")
    assert 磁盘.文件_更名(原文件名="新文件", 新文件名="另一个文件")
    assert not 磁盘.文件更名("新文件", "缺失")
    assert 磁盘.文件_删除(欲删除的文件名="另一个文件")
    assert not 磁盘.删除文件(源)
    assert not 磁盘.删除目录(源)
    assert 磁盘.删除文件(文件) and not 磁盘.删除文件(文件)
    assert 磁盘.删除目录(源) and not 磁盘.删除目录(源)
    assert 磁盘.删除目录("拷贝", 递归删除=True)
    assert not 磁盘.文件是否存在("拷贝")


def test_递归删除保护工作目录(tmp_path, monkeypatch):
    删除 = Mock()
    monkeypatch.setattr(磁盘.shutil, "rmtree", 删除)
    子目录 = tmp_path / "嵌套"
    子目录.mkdir()
    monkeypatch.chdir(子目录)
    assert not 磁盘.删除目录(".", 递归删除=True)
    assert not 磁盘.删除目录(tmp_path, 递归删除=True)
    删除.assert_not_called()


@pytest.mark.parametrize(
    "内容", [b"\0\xff", "测试", bytearray(b"a"), memoryview(b"b"), [1, 2], {"键": "值"}]
)
def test_文件读写(tmp_path, 内容):
    文件 = tmp_path / "父目录" / "文件"
    assert not 磁盘.写到文件(文件, 内容)
    assert 磁盘.文件_写出(文件, 内容)
    if isinstance(内容, (list, dict)):
        assert json.loads(磁盘.读入文本(文件)) == 内容
    elif isinstance(内容, str):
        assert 磁盘.读入文本(文件) == 内容
    else:
        assert 磁盘.读入文件(文件) == bytes(内容)
    assert 磁盘.写到文件(文件名=文件, 欲写入文件的数据="短")
    assert 文件.read_bytes() == "短".encode()


def test_读取缺失和解码失败(tmp_path):
    assert 磁盘.读入文件("缺失") == b""
    assert 磁盘.读入文本("缺失") == ""
    with pytest.raises(OSError):
        磁盘.读入文件(tmp_path)
    assert 磁盘.读入文本(tmp_path) is False
    assert 磁盘.写到文件("二进制", b"\xff")
    assert 磁盘.读入文本("二进制") is False


def test_无效内容不能清空已有文件(tmp_path):
    文件 = tmp_path / "原文"
    文件.write_bytes(b"abc")
    assert not 磁盘.写到文件(文件, object())
    assert not 磁盘.写到文件(文件, {"无效": object()})
    assert 文件.read_bytes() == b"abc"
    assert not 磁盘.文件_写出(文件 / "子项", "文本")
    assert not 磁盘.文件_保存(文件, object())


def test_保存空文件及未修改的文件(tmp_path):
    目标 = tmp_path / "空"
    assert 磁盘.文件_保存(目标, b"") and 目标.is_file()
    assert 磁盘.文件_保存("当前文件", "相同内容")
    assert 磁盘.文件_修改文件时间("当前文件", (1621211781, 1621211781))
    时间 = 磁盘.取文件修改时间("当前文件")
    assert 磁盘.文件_保存("当前文件", "相同内容")
    assert 磁盘.取文件修改时间("当前文件") == 时间
    assert 磁盘.文件_保存("当前文件", b"abc")
    assert 磁盘.读入文件("当前文件") == b"abc"
    assert 磁盘.文件_保存("子目录/新文件", b"")
    assert 磁盘.文件_是否为文件("子目录/新文件")


def test_追加文本自动创建父目录(tmp_path):
    目标 = tmp_path / "子目录" / "日志"
    assert 磁盘.文件_追加文本(目标, "第一行")
    assert 磁盘.文件_追加文本(目标, "第二行")
    assert 目标.read_text(encoding="utf-8") == "第一行\n第二行\n"


def test_路径解析和候选路径(tmp_path):
    路径 = tmp_path / "资料" / "文件.tar.gz"
    assert 磁盘.文件_取目录(路径) == str(路径.parent)
    assert 磁盘.路径_取目录名(路径.parent) == "资料"
    assert 磁盘.文件_取父目录(路径) == str(路径.parent)
    assert 磁盘.文件_路径取扩展名(路径) == ".gz"
    assert 磁盘.文件_取扩展名(路径) == "gz"
    assert 磁盘.文件_取扩展名(".配置") == ""
    assert 磁盘.文件_取文件名(路径) == "文件.tar.gz"
    assert 磁盘.文件_取文件名(路径, 是否需要拓展名=False) == "文件.tar"
    assert 磁盘.文件_是否为绝对路径(路径)
    assert not 磁盘.文件_是否为绝对路径("相对")
    assert 磁盘.路径优化(r"资料\甲//../乙") == os.path.join("资料", "乙")
    assert 磁盘.路径_合并(tmp_path, "资料", "文件.tar.gz") == str(路径)
    assert 磁盘.文件从列表中选取存在的文件路径([路径]) == ""
    assert 磁盘.文件从列表中选取存在的文件路径([路径, tmp_path, "."]) == tmp_path


def test_目录枚举和大小(tmp_path, monkeypatch):
    子目录 = tmp_path / "子目录"
    二级 = 子目录 / "深层"
    二级.mkdir(parents=True)
    (tmp_path / "甲.jpg.bak").write_bytes(b"a" * 1024 * 1024)
    (子目录 / "乙.jpg").touch()
    (二级 / "丙.txt").touch()
    assert set(磁盘.文件_目录文件列表()) == {"甲.jpg.bak", "子目录"}
    assert set(磁盘.文件_遍历子目录(tmp_path)[0][1]) == {"子目录"}
    assert 磁盘.文件_枚举(tmp_path, 递归子目录=False) == [str(tmp_path / "甲.jpg.bak")]
    assert set(磁盘.文件_枚举(tmp_path)) == {str(tmp_path / "甲.jpg.bak"), str(子目录 / "乙.jpg")}
    assert 磁盘.文件_枚举(tmp_path, name=".txt") == [str(二级 / "丙.txt")]
    assert len(磁盘.文件_递归获取所有文件(tmp_path)) == 3
    assert 磁盘.目录_枚举(tmp_path, False) == [str(子目录)]
    assert 磁盘.目录_枚举(tmp_path) == [str(子目录), str(二级)]
    assert 磁盘.目录_取文件夹大小(tmp_path) == "1.0-MB"
    monkeypatch.setattr(os.path, "getsize", lambda _: 1024**3)
    assert 磁盘.目录_取文件夹大小(tmp_path) == "3.0-GB"
    with pytest.raises(FileNotFoundError):
        磁盘.文件_枚举("缺失")


def test_遇到子目录先关闭当前扫描再按原顺序展开(tmp_path, monkeypatch):
    顺序 = ["a", "b/1", "b/2/i", "c", "d/1", "e"]
    for 名 in 顺序:
        文件 = tmp_path / 名
        文件.parent.mkdir(parents=True, exist_ok=True)
        文件.touch()
    扫描 = os.scandir
    正在读取 = False

    @contextmanager
    def 按名称扫描(路径):
        nonlocal 正在读取
        assert not 正在读取
        正在读取 = True
        with 扫描(路径) as 项目:
            yield sorted(项目, key=lambda 项: 项.name)
        正在读取 = False

    monkeypatch.setattr(os, "scandir", 按名称扫描)
    assert 磁盘.文件_递归获取所有文件(tmp_path) == [str(tmp_path / 名) for 名 in 顺序]
    assert 磁盘.目录_枚举(tmp_path) == [str(tmp_path / 名) for 名 in ("b", "b/2", "d")]
    assert not 正在读取


def test_目录层数可以超过调用栈上限(tmp_path):
    # 用子进程的短调用栈重现深层归档，避免长路径受 Windows 的路径长度限制。
    目录 = tmp_path.joinpath(*(["d"] * 55))
    目录.mkdir(parents=True)
    (目录 / "a.jpg").write_bytes(bytes(1024 * 1024))
    脚本 = """
import os
import sys
sys.path.insert(0, sys.argv[1])
from pyefun.核心支持库 import 磁盘操作 as 磁盘

sys.setrecursionlimit(42)
目录 = 磁盘.目录_枚举(".")
assert len(目录) == 55
文件 = [os.path.join(目录[-1], "a.jpg")]
assert 磁盘.文件_枚举(".") == 磁盘.文件_递归获取所有文件() == 文件
assert [层[0] for 层 in 磁盘.文件_遍历子目录()] == [".", *目录]
assert 磁盘.目录_取文件夹大小(".") == "1.0-MB"
assert sys.getrecursionlimit() == 42
"""
    subprocess.run(
        [sys.executable, "-I", "-c", 脚本, str(Path(__file__).resolve().parents[2])],
        cwd=tmp_path,
        check=True,
        timeout=20,
    )


def test_不递归进入目录符号链接(tmp_path):
    链接 = tmp_path / "循环"
    try:
        链接.symlink_to(tmp_path, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("当前平台或用户无法创建符号链接")
    assert 磁盘.目录_枚举(tmp_path) == [str(链接)]
    assert 磁盘.文件_递归获取所有文件(tmp_path) == []


def test_文件属性和权限(tmp_path):
    文件 = tmp_path / "内容"
    文件.write_bytes(b"abc")
    assert 磁盘.文件_是否为目录(tmp_path)
    assert not 磁盘.文件_是否为目录(文件)
    assert 磁盘.文件_是否为文件(文件)
    assert not 磁盘.文件_是否为文件(tmp_path)
    assert 磁盘.文件_取文件大小(文件) == 3
    assert 磁盘.文件_修改文件时间(文件, (1621211781, 1621211783))
    信息 = 文件.stat()
    assert 磁盘.文件_获取文件信息(文件) == (信息.st_atime, 信息.st_mtime, 3)
    assert 磁盘.取文件访问时间(文件) == 信息.st_atime
    assert 磁盘.取文件修改时间(文件) == 信息.st_mtime
    assert 磁盘.取文件创建时间(文件) == os.path.getctime(文件)
    assert 磁盘.文件_检查权限(文件, os.R_OK)
    assert not 磁盘.文件_检查权限("缺失")
    assert 磁盘.文件_修改权限(文件, stat.S_IREAD | stat.S_IWRITE) is None
    if os.name == "posix":
        assert stat.S_IMODE(文件.stat().st_mode) == 0o600
    with pytest.raises(FileNotFoundError):
        磁盘.文件_修改权限("缺失")
