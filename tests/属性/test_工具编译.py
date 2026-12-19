"""在临时目录用记录器模拟编译产物和缺失依赖，不启动进程或运行产物。"""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from hypothesis import example, given, settings
from hypothesis import strategies as st

import pyefun.编译器 as 编译包
from pyefun.编译器 import 编译器 as 编译

名称片段 = st.text("项目示例ab0123456789 #&()+_", max_size=16)


@given(st.lists(st.tuples(st.integers(1, 65535), 名称片段), min_size=1, max_size=6))
@settings(max_examples=30)
def test_编译入口始终指向当前实现的对象与任务状态(任务):
    """静态函数和类不被替换，状态在任务开始、结束时都从实现模块读取。"""
    assert {"编译文件", "编译_nuitka", "编译_pyinstaller", "pid", "上一次依赖"} <= set(
        编译包.__all__
    )
    for 名称 in 编译包.__all__:
        assert getattr(编译包, 名称) is getattr(编译, 名称)
    with patch.object(编译, "pid", None), patch.object(编译, "上一次依赖", ""):
        for 编号, 名称 in 任务:
            编译.pid, 编译.上一次依赖 = 编号, 名称
            assert (编译包.pid, 编译包.上一次依赖) == (编号, 名称)
            编译.pid, 编译.上一次依赖 = None, ""
            assert 编译包.pid is None and 编译包.上一次依赖 == ""


@given(名称片段, 名称片段, st.booleans())
@example("A & B", "一 二", True)
@settings(max_examples=35)
def test_编译参数保留路径边界和失败状态(脚本名, 输出名, 失败):
    with TemporaryDirectory() as 临时:
        根 = Path(临时).resolve()
        脚本 = 根 / f"脚本{脚本名}.py"
        输出 = 根 / f"输出{输出名}目录"
        with (
            patch.object(编译, "取python执行路径", return_value="模拟 Python"),
            patch.object(编译, "distribution"),
            patch.object(编译, "_执行", return_value=False if 失败 else "成功") as 执行,
        ):
            pyinstaller结果 = 编译.编译_pyinstaller(脚本)
            nuitka结果 = 编译.编译_nuitka(脚本, 输出, 根)
        assert pyinstaller结果 == (False if 失败 else "成功")
        assert nuitka结果 is (False if 失败 else None)
        第一次, 第二次 = 执行.call_args_list
        assert 第一次.args[0] == [
            "模拟 Python",
            "-m",
            "PyInstaller",
            "-F",
            "--copy-metadata=pyefun",
            str(脚本),
        ]
        assert "--include-distribution-metadata=pyefun" in 第二次.args[0]
        assert 第二次.args[0][-2:] == [f"--output-dir={输出}", str(脚本)]
        for 调用 in 执行.call_args_list:
            assert 调用.kwargs["cwd"] == 根 and 调用.kwargs["检查退出码"]
        assert not list(根.iterdir())


@given(st.booleans(), st.booleans(), st.booleans(), st.integers(0, 60))
@example(False, False, False, 8)
@example(True, False, False, 35)
@example(True, True, True, 3)
@settings(max_examples=40)
def test_编译失败不运行旧产物且成功后有限重试(编译成功, 跳过编译, 跳过依赖, 缺失数):
    with TemporaryDirectory() as 临时:
        根 = Path(临时).resolve()
        输出 = 根 / "输出"
        分发 = 输出 / "入口.dist"
        分发.mkdir(parents=True)
        产物 = 分发 / ("入口.exe" if sys.platform == "win32" else "入口.bin")
        产物.write_bytes(b"existing")
        构建 = Mock(return_value=None if 编译成功 else False)
        处理依赖 = Mock(side_effect=[True] * 缺失数 + [False])
        with (
            patch.object(编译, "编译_nuitka", 构建),
            patch.object(编译, "自动处理依赖缺失问题", 处理依赖),
            patch.object(编译, "日志", Mock()),
            patch.object(编译, "_执行", side_effect=AssertionError("禁止启动进程")),
        ):
            编译.编译文件(根 / "入口.py", 输出, 不编译=跳过编译, 不寻找依赖=跳过依赖)
        assert 构建.call_count == int(not 跳过编译)
        应检查 = (跳过编译 or 编译成功) and not 跳过依赖
        assert 处理依赖.call_count == (min(32, 缺失数 + 1) if 应检查 else 0)
        assert all(调用.args == (产物, 分发) for 调用 in 处理依赖.call_args_list)
        assert 产物.read_bytes() == b"existing"


@given(st.booleans(), st.booleans(), st.binary(max_size=60), st.binary(max_size=60))
@settings(max_examples=30)
def test_补充依赖幂等且保留目标内容(包, 已存在, 来源数据, 目标数据):
    with TemporaryDirectory() as 临时:
        根 = Path(临时)
        发布 = 根 / "发布"
        发布.mkdir()
        相对路径 = Path("库/__init__.py" if 包 else "库.py")
        来源 = 根 / 相对路径
        目标 = 发布 / 相对路径
        来源.parent.mkdir(exist_ok=True)
        来源.write_bytes(来源数据)
        if 已存在:
            目标.parent.mkdir(exist_ok=True)
            目标.write_bytes(目标数据)
        with (
            patch.object(编译, "cmd回显模式", return_value="No module named '库.组件'"),
            patch.object(编译, "定位模块所在路径", return_value=str(来源)) as 定位,
            patch.object(编译, "上一次依赖", ""),
        ):
            assert 编译.自动处理依赖缺失问题("模拟", 发布) is (not 已存在)
            定位.assert_called_once_with("库")
            assert 编译.自动处理依赖缺失问题("模拟", 发布) is False
        assert 目标.read_bytes() == (目标数据 if 已存在 else 来源数据)
        assert 来源.read_bytes() == 来源数据
