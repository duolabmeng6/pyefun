"""隔离全局状态，验证脚本入口、文件元数据、控制台及异常处理的历史约定。"""

import io
import os
import re
import sys
from contextlib import chdir, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

import pyefun as ef
from pyefun.核心支持库 import 公用函数

片段 = st.text("文件夹0123abc_ ", min_size=0, max_size=8)


@given(片段, 片段, st.booleans())
@settings(max_examples=25)
def test_入口工作目录与资源目录按运行模式独立选择(入口, 资源, 打包):
    """b8c2473、8d05313、c72ade2：工作目录可以变化，脚本入口与解包位置不变。"""
    with TemporaryDirectory() as 临时:
        根 = Path(临时).resolve()
        脚本 = 根 / "入口" / f"主{入口}.py"
        资源名 = f"数据{资源}.txt"
        with (
            patch.object(sys, "path", [str(根 / "脚本目录"), *sys.path[1:]]),
            patch.object(sys, "argv", [str(脚本)]),
            patch.object(sys, "frozen", 打包, create=True),
            patch.object(sys, "_MEIPASS", str(根 / "解包") if 打包 else None, create=True),
        ):
            for 名称 in ("甲", "乙"):
                工作 = 根 / 名称
                工作.mkdir()
                with chdir(工作):
                    assert ef.取执行文件名() == 脚本.name
                    assert ef.取当前目录() == str(工作)
                    assert ef.取运行目录() == (str(脚本.parent) if 打包 else sys.path[0])
                    资源目录 = 根 / "解包" if 打包 else 工作
                    assert ef.取资源文件路径(资源名) == str(资源目录 / 资源名)


@given(st.integers(), st.one_of(st.none(), st.text(max_size=25)))
def test_退出保留整数或消息并兼容空入口(整数, 消息):
    """c72ade2：用 SystemExit 捕获退出意图，不能丢弃调用者的参数。"""
    with patch.object(sys, "argv", []):
        assert ef.取执行文件名() == ""
    for 代码 in (整数, 消息):
        with pytest.raises(SystemExit) as 退出:
            ef.结束(代码)
        assert 退出.value.code == 代码


@given(st.integers(1, 200))
@example(1)
@example(4)
def test_进度条从首项到末项单调且只在末尾换行(总数):
    """c72ade2：第 0 项已完成一份工作，最后一项才完成全部。"""
    with redirect_stdout(io.StringIO()) as 输出:
        for 索引 in range(总数):
            ef.进度条(索引, 总数)
    文本 = 输出.getvalue()
    assert 文本.endswith("100%\n") and 文本.count("\n") == 1
    各项 = re.findall(r"\r\[([> ]{100})\]([0-9.]+)%", 文本)
    assert len(各项) == 总数
    长度 = [条.count(">") for 条, _ in 各项]
    assert 长度 == [int(i / 总数 * 100) for i in range(1, 总数 + 1)]
    百分比 = [float(值) for _, 值 in 各项]
    assert 百分比 == sorted(百分比)
    assert 百分比 == pytest.approx([i * 100 / 总数 for i in range(1, 总数 + 1)], rel=5e-6)


@given(st.integers(1, 10000), st.integers(0, 10000))
def test_非法进度不输出(总数, 距离):
    with redirect_stdout(io.StringIO()) as 输出:
        for 索引, 总量 in ((-距离 - 1, 总数), (总数 + 距离, 总数), (0, -距离)):
            with pytest.raises(ValueError):
                ef.进度条(索引, 总量)
    assert 输出.getvalue() == ""


@given(st.integers(946684800, 1893456000), st.binary(max_size=50))
@settings(max_examples=30)
def test_文件时间以操作系统实际报告的秒为准(时间, 数据):
    """b8c2473：ctime 在 Unix 表示元数据变更，不能用 mtime 代替。"""
    with TemporaryDirectory() as 临时:
        文件 = Path(临时, "时间")
        文件.write_bytes(数据)
        assert ef.文件_修改文件时间(文件, (时间, 时间 + 2))
        assert ef.取文件创建时间(文件) == os.path.getctime(文件)
        assert ef.取文件修改时间(文件) == os.path.getmtime(文件)
        assert ef.文件_获取文件信息(文件) == (
            os.path.getatime(文件),
            os.path.getmtime(文件),
            len(数据),
        )


@given(st.integers(1, 5))
@settings(max_examples=5)
def test_目录不能复制到子树也不能递归删除祖先(深度):
    """9fa6ab1：拦截所有复制和删除操作，仅验证拒绝条件。"""
    with TemporaryDirectory() as 临时:
        根 = Path(临时).resolve()
        工作目录 = 根.joinpath(*(["子"] * 深度))
        工作目录.mkdir(parents=True)
        with (
            chdir(工作目录),
            patch("shutil.rmtree") as 删除,
            patch("shutil.copytree") as 复制,
        ):
            for 目标 in (工作目录, *工作目录.parents):
                assert ef.删除目录(目标, 递归删除=True) is False
            assert ef.复制目录(根, 根) is False
            assert ef.复制目录(根, 工作目录 / "副本") is False
            删除.assert_not_called()
            复制.assert_not_called()


@given(st.text(max_size=32), st.integers(1, 4))
@example("汉\r\n字\0", 2)
@settings(max_examples=25)
def test_目录项数不受相对路径长度限制且等值保存不调用写入(内容, 长度):
    """b6c25ba、ccf40a5、9fa6ab1：短目录名也要查全，深层 UTF-8 文本只写一次。"""
    with TemporaryDirectory() as 临时, chdir(临时):
        根 = "夹" * 长度
        for 编号 in range(长度 + 1):
            路径 = Path(根, f"目录{编号}", "子目录", "文件")
            assert ef.文件_写出(路径, 内容.encode())
            assert ef.读入文本(路径) == 内容
            with patch("pyefun.核心支持库.磁盘操作.文件_写出") as 写入:
                assert ef.文件_保存(路径, 内容) is True
                写入.assert_not_called()
            assert sorted(ef.文件_递归获取所有文件(根)) == sorted(
                str(Path(根, f"目录{i}", "子目录", "文件")) for i in range(编号 + 1)
            )


@given(st.text(max_size=48))
@example("中英文字🙂")
def test_控制台原地重配置两条流为UTF8(文本):
    """c998f3d、9fa6ab1：重配置后写入相同对象，两个输出目标都保持可用。"""
    with (
        io.TextIOWrapper(io.BytesIO(), encoding="ascii", newline="") as 标准,
        io.TextIOWrapper(io.BytesIO(), encoding="ascii", newline="") as 错误,
        patch.object(sys, "stdout", 标准),
        patch.object(sys, "stderr", 错误),
    ):
        ef.控制台_设置编码为UTF8()
        assert sys.stdout is 标准 and sys.stderr is 错误
        for 流 in (标准, 错误):
            assert 流.encoding == "utf-8" and 流.line_buffering
            流.write(文本)
            流.flush()
            assert 流.buffer.getvalue() == 文本.encode()


@given(st.text(max_size=50))
def test_嵌套异常仍指向传入异常的原始文件和行号(消息):
    """7d2634b、9fa6ab1：当前处理的另一异常不能替换原始回溯。"""
    try:
        raise ValueError(消息)
    except ValueError as 原始:
        回溯 = 原始.__traceback__
        try:
            raise RuntimeError("嵌套")
        except RuntimeError:
            提示 = ef.报错信息(原始)
        assert 提示[0] == "ValueError：" + 消息
        assert f'File "{回溯.tb_frame.f_code.co_filename}", line {回溯.tb_lineno}' in 提示[1]


@given(st.lists(st.integers(0, 2), min_size=1, max_size=8))
@example([0, 1, 2, 0])
def test_根包和系统入口读取最新设置且局部整数保持导入值(序列):
    """454ee9c：导入时读到的整数不随之后的设置而改变。"""
    with patch.object(公用函数, "异常显示信息", 2):
        from pyefun import 异常显示信息 as 局部

        for 级别 in 序列:
            ef.设置_异常处理_显示信息(级别)
            assert ef.系统.异常显示信息 == ef.异常显示信息 == 级别
            assert 局部 == 2


_异常片段 = st.sampled_from(
    (
        "'",
        "''",
        "前缀",
        "\r",
        "\n",
        "\r\n",
        "\u2028",
        "int",
        "' object has no attribute '",
        "' object is not subscriptable",
        "'bool' object has no attribute 'x'",
        "object",
        "缺少",
        " ",
    )
)


@given(st.lists(_异常片段, max_size=25).map("".join))
@example("前文'无关\n提示：'int' object is not subscriptable")
@example("前缀'a' object has no attribute 'b' object has no attribute 'c'\n另起一行")
@example("'A' object is not subscriptable\r\n'B' object is not subscriptable")
@example("'" * 100)
def test_逐行匹配与旧版首个贪婪匹配的分组和提示相同(原信息):
    """同一行允许引号、多重后缀和空捕获，跨行只读取最早命中的那一行。"""
    旧取项 = re.search("'(.*)' object is not subscriptable", 原信息)
    旧属性 = re.search("'(.*)' object has no attribute '(.*)'", 原信息)
    for 旧, 新 in (
        (旧取项, 公用函数._不可取项.search(原信息)),
        (旧属性, 公用函数._缺少属性.search(原信息)),
    ):
        assert (新.groups() if 新 else None) == (旧.groups() if 旧 else None)
    取项提示 = f"{ef.类型中文化(旧取项[1])}不支持按索引取项" if 旧取项 else "TypeError：" + 原信息
    属性提示 = (
        f"{ef.类型中文化(旧属性[1])}没有属性‘{旧属性[2]}’"
        if 旧属性
        else "AttributeError：" + 原信息
    )
    assert ef.提示("TypeError", 原信息) == 取项提示
    assert ef.提示("AttributeError", 原信息) == 属性提示
