"""验证环境、控制台、标识符和本地表达式工具。"""

import os
import socket
import sys
from uuid import UUID

import pytest

from pyefun.核心易函数支持库 import 实用函数 as 工具


def test_标识和校验():
    assert UUID(工具.取uuid()).version == 4
    标识 = 工具.取短id()
    assert len(标识) == 8 and 标识.isalnum() and 标识.isascii()
    assert 工具.取md5("abc") == "900150983cd24fb0d6963f7d28e17f72"
    assert 工具.取md5("中文", "gbk") == 工具.取数据md5("中文".encode("gbk"))
    数组 = [1, 2, 3]
    assert 工具.数组_随机排序(数组) is None
    assert sorted(数组) == [1, 2, 3]


def test_本地环境(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["子目录/主程序.py"])
    assert 工具.取执行文件名() == "主程序.py"
    assert 工具.取桌面目录() == os.path.join(os.path.expanduser("~"), "Desktop")
    名称 = "PYEFUN_TEST_ENV_TEMP"
    monkeypatch.setenv(名称, "")
    monkeypatch.delenv(名称)
    assert 工具.读环境变量(名称) is None
    assert 工具.写环境变量(名称, "值") == "值"
    assert 工具.写环境变量(名称, "替换") == "值"
    assert 工具.读环境变量(名称) == "值"
    assert 工具.取主机名() == socket.gethostname()
    assert 工具.转换为IP地址("127.0.0.1") == "127.0.0.1"


def test_控制台(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda: "命令")
    assert 工具.标准输入() == "命令"
    工具.标准输出("命令", 1)
    工具.单行覆盖输出(2)
    assert capsys.readouterr().out == "命令 1\n\r 2"
    工具.进度条(0, 2)
    工具.进度条(1, 2)
    显示 = capsys.readouterr().out
    assert "50%" in 显示 and 显示.endswith("100%\n")
    with pytest.raises(ValueError):
        工具.进度条(0, 0)
    with pytest.raises(SystemExit) as exc:
        工具.结束(4)
    assert exc.value.code == 4


def test_受信任的表达式():
    局部 = {}
    工具.执行python代码("结果 = 甲 + 1", {"甲": 1}, 局部)
    assert 工具.运行python代码("结果 * 2", {}, 局部) == 4
