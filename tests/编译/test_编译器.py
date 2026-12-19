"""离线验证命令构造和本地文件行为，禁止启动外部进程。"""

import os
import subprocess
import sys
import sysconfig
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

import pyefun.编译器 as 编译包
from pyefun.编译器 import 编译器 as 编译


@pytest.fixture(autouse=True)
def 隔离(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(编译, "取运行目录", lambda: str(tmp_path))
    monkeypatch.setattr(编译, "日志", 编译.日志类())
    monkeypatch.setattr(编译, "上一次依赖", "")
    monkeypatch.setattr(编译.subprocess, "Popen", Mock(side_effect=AssertionError("禁止真实命令")))
    monkeypatch.setattr(编译, "_动态导包", Mock(side_effect=AssertionError("禁止访问真实进程树")))


@pytest.fixture
def 假进程(monkeypatch):
    进程 = MagicMock(pid=54321, returncode=0)
    进程.communicate.return_value = ("第一行\n第二行\n", None)
    进程.__enter__.return_value = 进程
    启动 = Mock(return_value=进程)
    monkeypatch.setattr(编译.subprocess, "Popen", 启动)
    return 启动, 进程


def test_命令参数日志及环境(假进程, tmp_path, monkeypatch):
    启动, 进程 = 假进程
    消息 = []
    编译.日志.设置日志回调函数(fc=消息.append)
    monkeypatch.setenv("PATH", "旧路径")
    指令 = ["程序", "带 空格 & 符号"]
    assert 编译.运行命令(指令, True, "新路径", timeout=8, cwd=tmp_path) == "第一行\n第二行\n"
    assert 消息 == ["第一行", "第二行"]
    进程.communicate.assert_called_once_with(timeout=8)
    assert 启动.call_args.args == (指令,)
    assert 启动.call_args.kwargs["shell"] is False
    assert 启动.call_args.kwargs["cwd"] == tmp_path
    assert 启动.call_args.kwargs["env"]["PATH"] == os.pathsep.join(("新路径", "旧路径"))
    assert os.environ["PATH"] == "旧路径"
    assert 编译.pid is None
    编译.停止运行()
    进程.kill.assert_not_called()
    进程.returncode = 1
    assert 编译.运行命令("兼容命令") == "第一行\n第二行\n"
    assert 启动.call_args.kwargs["shell"] is True


def test_超时会停止且不会保留旧进程号(假进程, monkeypatch):
    _, 进程 = 假进程
    进程.poll.return_value = None
    进程.communicate.side_effect = subprocess.TimeoutExpired("示例", 5)
    结束 = Mock(return_value=False)
    monkeypatch.setattr(编译, "结束进程和子进程", 结束)
    assert 编译.cmd回显模式(["避免执行"]) is False
    进程.communicate.assert_called_once_with(timeout=5)
    结束.assert_called_once_with(进程.pid)
    进程.kill.assert_called_once()
    assert 编译.pid is None
    编译.停止运行()
    进程.kill.assert_called_once()


def test_停止运行使用当前句柄(假进程, monkeypatch):
    _, 进程 = 假进程
    进程.poll.return_value = None
    停止 = Mock(return_value=None)
    monkeypatch.setattr(编译, "结束进程和子进程", 停止)

    def 运行中(timeout):
        assert 编译.pid == 进程.pid
        assert 编译包.pid == 进程.pid
        编译.停止运行()
        return "", None

    进程.communicate.side_effect = 运行中
    assert 编译.运行命令(["示例"]) == ""
    停止.assert_called_once_with(进程.pid)
    assert 编译.pid is None
    assert 编译包.pid is None


def test_只允许停止自己的后代进程(monkeypatch):
    assert 编译.结束进程和子进程(0) is False
    assert 编译.结束进程和子进程(os.getpid()) is False
    目标, 当前, 子进程 = Mock(), Mock(), Mock()
    假库 = SimpleNamespace(
        Process=lambda pid=None: 目标 if pid else 当前, NoSuchProcess=ProcessLookupError
    )
    monkeypatch.setattr(编译, "_动态导包", lambda _: 假库)
    目标.parents.return_value = []
    模拟编号 = os.getpid() + 100
    assert 编译.结束进程和子进程(模拟编号) is False
    目标.kill.assert_not_called()
    目标.parents.return_value = [当前]
    已退出 = Mock()
    已退出.terminate.side_effect = ProcessLookupError()
    目标.children.return_value = [子进程, 已退出]
    assert 编译.结束进程和子进程(模拟编号) is None
    子进程.terminate.assert_called_once()
    目标.kill.assert_called_once()


def test_编译器版本判断(monkeypatch):
    查询 = Mock(
        side_effect=[
            "gcc version 13.3.0 (GCC)\r\n",
            "2.5.6\nExecutable: python\n",
            FileNotFoundError(),
            False,
        ]
    )
    monkeypatch.setattr(编译, "运行命令", 查询)
    assert 编译.取gcc版本() == "13.3.0"
    assert 编译.取nuitka版本() == "2.5.6"
    assert 编译.取gcc版本() == "没有找到gcc"
    assert 编译.取nuitka版本() == "没有找到nuitka"
    assert 编译.取python执行路径() == sys.executable
    assert 编译.取python版本() == f"Python {sys.version.split()[0]}"
    assert 编译.取pythonSitePackages目录() == sysconfig.get_path("purelib")


def test_工具包缺失时只提示(monkeypatch):
    monkeypatch.setattr(编译, "取gcc版本", Mock(side_effect=["没有找到gcc", "14", "14"]))
    monkeypatch.setattr(编译, "取nuitka版本", Mock(side_effect=["没有找到nuitka", "2.6"]))
    assert 编译.初始化编译环境() is False
    assert 编译.初始化编译环境() is False
    assert 编译.初始化编译环境() is True


def test_使用本地归档不下载安装(tmp_path, monkeypatch):
    from pyefun.编码解码 import zip解压缩

    目录 = tmp_path / "bulidLib"
    目录.mkdir()
    for 名称 in ("ccache-3.7.12-windows-32.zip", "depends22_x64.zip", "mingw64.7z"):
        (目录 / 名称).touch()
    解压 = Mock()
    monkeypatch.setattr(zip解压缩, "zip解压", 解压)
    monkeypatch.setattr(编译, "解压7z", Mock())
    monkeypatch.setattr(编译, "取gcc版本", Mock(side_effect=["没有找到gcc", "14"]))
    monkeypatch.setattr(编译, "取nuitka版本", lambda: "2.7")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(sys, "platform", "win32")
    assert 编译.初始化编译环境()
    assert 解压.call_count == 2
    编译.解压7z.assert_called_once_with(目录 / "mingw64.7z", 目录)


def test_进程环境和控制台(monkeypatch):
    monkeypatch.setenv("PATH", "原目录")
    编译.设置系统PATH环境变量("新目录")
    编译.设置系统PATH环境变量("新目录")
    assert os.environ["PATH"] == os.pathsep.join(("原目录", "新目录"))
    monkeypatch.setattr(sys, "platform", "linux")
    assert 编译.显示控制台窗口() is None
    assert 编译.隐藏控制台窗口() is None


def test_模块定位不执行初始化(tmp_path, monkeypatch):
    目录 = tmp_path / "测试包"
    目录.mkdir()
    (目录 / "__init__.py").write_text("raise AssertionError", encoding="utf-8")
    模块 = 目录 / "内部.py"
    模块.write_text("raise AssertionError", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    assert 编译.定位模块所在路径("测试包.内部") == str(模块)
    assert 编译.定位模块所在路径("不存在的模块") == ""
    assert 编译.定位模块所在路径("任意;命令") == ""
    assert "测试包" not in sys.modules


def test_打包环境使用外部解释器(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(编译.shutil, "which", lambda _: "python")
    monkeypatch.setattr(编译, "运行命令", Mock(side_effect=["Python 3.11\r\n", str(tmp_path)]))
    assert 编译.取python执行路径() == "python"
    assert 编译.取python版本() == "Python 3.11"
    (tmp_path / "模块.py").touch()
    assert 编译.定位模块所在路径("模块") == str(tmp_path / "模块.py")
    assert 编译.定位模块所在路径("../模块") == ""


def test_未安装发行包时也能打包其他脚本(tmp_path, 假进程, monkeypatch):
    启动, _ = 假进程
    monkeypatch.setattr(编译, "distribution", Mock(side_effect=编译.PackageNotFoundError))
    文件 = tmp_path / "无依赖.py"
    assert 编译.编译_pyinstaller(文件) is not False
    assert 启动.call_args.args[0] == [sys.executable, "-m", "PyInstaller", "-F", str(文件)]
    assert 编译.编译_nuitka(文件, tmp_path, "") is None
    assert "--include-distribution-metadata=pyefun" not in 启动.call_args.args[0]


def test_脚本和编译参数不会拼接进命令行(tmp_path, 假进程, monkeypatch):
    启动, 进程 = 假进程
    文件 = tmp_path / "带空格 & 符号.py"
    monkeypatch.setattr(编译, "distribution", Mock())
    编译.运行设计好的文件(文件)
    assert 启动.call_args.args[0] == [sys.executable, str(文件.resolve())]
    assert 启动.call_args.kwargs["cwd"] == 文件.parent.resolve()
    assert 编译.编译_pyinstaller(文件) == "第一行\n第二行\n"
    assert 启动.call_args.args[0] == [
        sys.executable,
        "-m",
        "PyInstaller",
        "-F",
        "--copy-metadata=pyefun",
        str(文件.resolve()),
    ]
    assert not (tmp_path / "编译.bat").exists()
    assert 编译.编译_nuitka(文件, tmp_path, "") is None
    assert "--include-distribution-metadata=pyefun" in 启动.call_args.args[0]
    进程.communicate.assert_called_with(timeout=1200)
    assert 启动.call_args.args[0][-1] == str(文件.resolve())
    assert 启动.call_args.kwargs["shell"] is False
    编译.解压7z("本地归档.7z", tmp_path)
    assert f"-o{tmp_path.resolve()}" in 启动.call_args.args[0]
    进程.returncode = 1
    assert 编译.编译_nuitka(文件, tmp_path, "") is False
    assert 编译.编译_pyinstaller(文件) is False
    with pytest.raises(OSError):
        编译.解压7z("出错.7z", tmp_path)


def test_仅复制已定位且缺失的依赖(tmp_path, monkeypatch):
    输出 = tmp_path / "分发"
    输出.mkdir()
    模块 = tmp_path / "功能.py"
    模块.write_bytes(b"test")
    包 = tmp_path / "工具包"
    包.mkdir()
    (包 / "__init__.py").touch()
    回显 = Mock(
        side_effect=[
            False,
            "成功",
            "No module named '../危险'",
            "No module named '缺失'",
            "No module named '功能'",
            "No module named '功能'",
            "No module named '工具包.内部'",
        ]
    )
    monkeypatch.setattr(编译, "cmd回显模式", 回显)
    monkeypatch.setattr(
        编译,
        "定位模块所在路径",
        Mock(side_effect=["", str(模块), str(模块), str(包 / "__init__.py")]),
    )
    for _ in range(4):
        assert not 编译.自动处理依赖缺失问题("程序", 输出)
    assert 编译.自动处理依赖缺失问题("程序", 输出)
    assert (输出 / "功能.py").read_bytes() == b"test"
    模块.write_bytes(b"new")
    assert not 编译.自动处理依赖缺失问题("程序", 输出)
    assert (输出 / "功能.py").read_bytes() == b"test"
    assert 编译.自动处理依赖缺失问题("程序", 输出)
    assert (输出 / "工具包" / "__init__.py").exists()


def test_编译失败不运行旧产物及依赖循环上限(tmp_path, monkeypatch):
    资源 = tmp_path / "resources"
    资源.mkdir()
    (资源 / "模板").touch()
    脚本 = tmp_path / "示例.v2.py"
    脚本.touch()
    分发 = tmp_path / "o" / "示例.v2.dist"
    分发.mkdir(parents=True)
    产物 = 分发 / ("示例.v2.exe" if sys.platform == "win32" else "示例.v2.bin")
    产物.touch()
    执行 = Mock(return_value=False)
    检查 = Mock(return_value=True)
    monkeypatch.setattr(编译, "编译_nuitka", 执行)
    monkeypatch.setattr(编译, "自动处理依赖缺失问题", 检查)
    编译.编译文件(脚本)
    执行.assert_called_once()
    检查.assert_not_called()
    编译.编译文件(脚本, 不编译=True, 不寻找依赖=True)
    检查.assert_not_called()
    编译.编译文件(脚本, 不编译=True)
    assert 检查.call_count == 32
    assert 检查.call_args.args == (Path(产物).resolve(), 分发.resolve())
    assert (分发 / "resources" / "模板").exists()
