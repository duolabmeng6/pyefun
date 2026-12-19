"""仅使用模拟平台、内存流与调用记录，核验系统接口的跨模块约定。"""

import io
import os
import string
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from pyefun.核心支持库 import 系统处理 as 系统
from pyefun.核心易函数支持库 import 实用函数 as 工具

文本 = st.text(max_size=40)
参数 = st.lists(文本, min_size=1, max_size=6)
字符集 = string.ascii_letters + string.digits
平台名 = st.sampled_from(("windows", "linux", "darwin", "win32", "未知", ""))


@given(平台名, st.integers(0, 255), st.booleans())
def test_平台判断互斥且与打包标记无关(名称, 掩码, 打包):
    混排 = "".join(字.upper() if 掩码 & (1 << i) else 字 for i, 字 in enumerate(名称))
    环境 = SimpleNamespace(_MEIPASS="") if 打包 else SimpleNamespace()
    with (
        patch.object(系统, "platform", SimpleNamespace(system=lambda: 混排)),
        patch.object(系统, "sys", 环境),
    ):
        实际 = 系统.系统_是否为window系统(), 系统.系统_是否为linux系统(), 系统.系统_是否为mac系统()
        assert 实际 == tuple(名称 == 候选 for 候选 in ("windows", "linux", "darwin"))
        assert 系统.是否为PyInstaller编译后环境() is 打包


@given(st.one_of(文本, 参数, 参数.map(tuple)), st.integers(-128, 255), 文本, st.floats(0, 60))
@example(["命令", "一 二", "", "a&b"], 7, "失败\n", 0.025)
def test_命令参数与输出完整保留并独立转发等待和退出(命令, 状态, 输出, 秒):
    后端 = Mock()
    后端.run.return_value = SimpleNamespace(stdout=输出, returncode=状态)
    后端.exit.side_effect = SystemExit
    with patch.multiple(系统, subprocess=后端, time=后端), patch.object(工具, "sys", 后端):
        assert 系统.运行(命令) == 输出
        系统.延时(秒)
        with pytest.raises(SystemExit):
            工具.结束(状态)
    assert 后端.mock_calls == [
        call.run(命令, shell=isinstance(命令, str), stdout=后端.PIPE, text=True, check=False),
        call.sleep(秒),
        call.exit(状态),
    ]


@given(st.lists(st.tuples(st.sampled_from(("变量A", "变量B")), 文本), min_size=1, max_size=10))
@example([("变量A", ""), ("变量B", "值"), ("变量A", "替代")])
def test_环境变量按键保留第一次写入含空值(操作):
    环境 = SimpleNamespace(environ={})
    with patch.object(工具, "os", 环境):
        for 序号, (键, 值) in enumerate(操作):
            先前 = [旧值 for 名称, 旧值 in 操作[:序号] if 名称 == 键]
            assert 工具.读环境变量(键) == (先前[0] if 先前 else None)
            assert 工具.写环境变量(键, 值) == 工具.读环境变量(键) == (先前 or [值])[0]
    assert 环境.environ == dict(reversed(操作))


@given(st.lists(st.text("中文🙂abc \t", max_size=20), min_size=1, max_size=6))
def test_逐行读写和覆盖输出使用同一重配置流(各行):
    输入 = io.StringIO("".join(行 + "\n" for 行 in 各行))
    with io.TextIOWrapper(io.BytesIO(), encoding="ascii", newline="") as 输出:
        环境 = SimpleNamespace(stdout=输出, stderr=None)
        with patch("sys.stdin", 输入), patch("sys.stdout", 输出), patch.object(系统, "sys", 环境):
            assert 系统.控制台_取当前编码为() == "ascii"
            系统.控制台_设置编码为UTF8()
            assert 系统.控制台_取当前编码为() == "utf-8"
            for 行 in 各行:
                assert 工具.标准输入() == 行
                工具.标准输出(行)
                工具.单行覆盖输出(行)
            with pytest.raises(EOFError):
                工具.标准输入()
            输出.flush()
            assert 输出.buffer.getvalue() == "".join(f"{行}\n\r {行}" for 行 in 各行).encode()


@given(st.text("abc012", min_size=1, max_size=12), st.ip_addresses(v=4))
def test_主机解析与桌面路径来自各自替身(名称, 地址):
    网络, 路径 = Mock(), Mock(join=os.path.join)
    网络.gethostname.return_value = 名称
    网络.gethostbyname.return_value = str(地址)
    路径.expanduser.return_value = f"模拟目录 {名称}"
    with patch.object(工具, "socket", 网络), patch.object(工具, "os", SimpleNamespace(path=路径)):
        assert 工具.转换为IP地址(工具.取主机名()) == str(地址)
        assert 工具.取桌面目录() == os.path.join(f"模拟目录 {名称}", "Desktop")
    assert 网络.mock_calls == [call.gethostname(), call.gethostbyname(名称)]
    路径.expanduser.assert_called_once_with("~")


@given(st.uuids(version=4), st.text(字符集, min_size=8, max_size=8))
def test_标识符按原顺序保留替身生成的内容(编号, 字符):
    来源 = Mock()
    来源.uuid4.return_value = 编号
    来源.choice.side_effect = 字符
    with patch.object(工具, "uuid", 来源), patch.object(工具, "secrets", 来源):
        assert 工具.取uuid() == str(编号)
        assert 工具.取短id() == 字符
    assert 来源.mock_calls == [call.uuid4(), *([call.choice(字符集)] * 8)]
