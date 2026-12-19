"""跨平台系统工具测试。"""

import io
import sys

import pytest

from pyefun.核心支持库 import 系统处理 as 系统


@pytest.mark.parametrize(
    "平台, 预期",
    [
        ("Windows", (True, False, False)),
        ("Linux", (False, True, False)),
        ("Darwin", (False, False, True)),
        ("Other", (False, False, False)),
    ],
)
def test_平台判断(monkeypatch, 平台, 预期):
    monkeypatch.setattr(系统.platform, "system", lambda: 平台)
    assert (
        系统.系统_是否为window系统(),
        系统.系统_是否为linux系统(),
        系统.系统_是否为mac系统(),
    ) == 预期


def test_打包环境识别(tmp_path, monkeypatch):
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    assert not 系统.是否为PyInstaller编译后环境()
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert 系统.是否为PyInstaller编译后环境()


def test_控制台重配置保留原流(monkeypatch):
    with io.TextIOWrapper(io.BytesIO(), encoding="ascii") as 输出, monkeypatch.context() as 临时:
        临时.setattr(sys, "stdout", 输出)
        临时.setattr(sys, "stderr", io.StringIO())
        系统.控制台_设置编码为UTF8()
        assert sys.stdout is 输出
        assert 系统.控制台_取当前编码为() == "utf-8"
        assert 输出.line_buffering
        临时.setattr(sys, "stdout", None)
        系统.控制台_设置编码为UTF8()
        assert 系统.控制台_取当前编码为() is None


def test_延时(monkeypatch):
    调用 = []
    monkeypatch.setattr(系统.time, "sleep", 调用.append)
    assert 系统.延时(秒=0.1) is None
    assert 调用 == [0.1]


def test_命令和参数列表(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert 系统.运行(cmd="echo pyefun").strip() == "pyefun"
    启动 = [sys.executable, "-c"]
    参数 = "a & b | c"
    assert 系统.运行([*启动, "import sys; print(sys.argv[1])", 参数]) == 参数 + "\n"
    assert 系统.运行([*启动, "print('out'); raise SystemExit(2)"]) == "out\n"
    with pytest.raises(FileNotFoundError):
        系统.运行([str(tmp_path / "缺失程序")])
