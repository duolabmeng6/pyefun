"""验证第三方工具的参数、缓存和状态管理。"""

import asyncio
import ctypes
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from pyefun.模块.协程池 import 协程池
from pyefun.模块.终端类 import 终端类


def test_文件事件(capsys):
    pytest.importorskip("watchdog")
    from watchdog.events import DirCreatedEvent, FileDeletedEvent, FileModifiedEvent

    from pyefun.模块.文件监控 import FileEventHandler

    处理器 = FileEventHandler()
    for 事件 in (DirCreatedEvent("a"), FileDeletedEvent("b"), FileModifiedEvent("c")):
        处理器.dispatch(事件)
    assert capsys.readouterr().out.splitlines() == [
        "directory created:a",
        "file deleted:b",
        "file modified:c",
    ]


def test_扩展池非阻塞模式():
    pytest.importorskip("gevent")
    from pyefun.模块.协程池Gevent import 协程池 as 扩展池

    with pytest.raises(ValueError):
        扩展池(0)
    池 = 扩展池(2, 投递任务时阻塞=False)
    try:
        结果 = 池.投递任务(str, 3)
        assert 结果.get(timeout=3) == "3"
        池.等待()
        assert 池.已投递任务数量 == 0
    finally:
        池.关闭()


def test_协程边界():
    循环 = asyncio.new_event_loop()
    循环.close()
    with pytest.raises(ValueError):
        协程池(loop=循环)
    池 = 协程池(2)
    try:
        with pytest.raises(ValueError):
            池.task_progress(0)
        任务 = asyncio.run_coroutine_threadsafe(
            池.async_semaphore_func(asyncio.sleep(0, result="值")), 池._loop
        )
        assert 任务.result(timeout=5) == "值"

        async def 池内关闭():
            池.等待()

        非法关闭 = 池.投递任务(池内关闭)
        with pytest.raises(RuntimeError):
            非法关闭.result(timeout=5)
    finally:
        池.等待()


def test_终端边界(monkeypatch):
    终端 = 终端类()
    with pytest.raises(RuntimeError):
        终端.标准输入(b"test")
    模拟 = Mock()
    模拟.return_value.poll.return_value = None
    monkeypatch.setattr("subprocess.Popen", 模拟)
    终端.运行(["test"])
    with pytest.raises(RuntimeError):
        终端.运行(["test2"])
    assert 模拟.call_count == 1 and 模拟.call_args.kwargs["shell"] is False


def test_通用命令与下载(monkeypatch, tmp_path):
    库 = pytest.importorskip("ubelt")
    from pyefun.模块 import 通用实用函数 as 工具

    目标 = str(tmp_path / "文件")
    命令 = Mock(return_value={"out": "结果"})
    monkeypatch.setattr(库, "cmd", 命令)
    assert 工具.运行命令(["命令", "参数"], 运行目录=str(tmp_path)) == "结果"
    assert not 命令.call_args.kwargs["shell"]
    for 方法, 底层 in [(工具.下载文件, "download"), (工具.下载文件缓存, "grabdata")]:
        模拟 = Mock(return_value=目标)
        monkeypatch.setattr(库, 底层, 模拟)
        assert 方法("源", 目标) == 库.shrinkuser(目标)
        模拟.assert_called_once_with("源", fpath=目标, verbose=0)
    链接 = Mock(return_value=目标)
    monkeypatch.setattr(库, "symlink", 链接)
    assert 工具.创建连接("来源", 目标) == 目标
    链接.assert_called_once_with("来源", 目标, False, 0)


@pytest.mark.parametrize(
    "原值,目标", [(0xC0, 0x80), (0xF7, 0xB7), (7, 0x87), (0x87, 0x87), (None, None)]
)
def test_关闭快速编辑保留控制台输入设置(monkeypatch, 原值, 目标):
    pytest.importorskip("ubelt")
    from ctypes.wintypes import DWORD

    from pyefun.模块.通用实用函数 import cmd禁止快速编辑

    def 读取(句柄, 地址):
        if 原值 is None:  # 输入已重定向
            return False
        ctypes.cast(地址, ctypes.POINTER(DWORD))[0] = 原值
        return True

    系统 = Mock()
    系统.GetStdHandle.return_value = 15
    系统.GetConsoleMode.side_effect = 读取
    monkeypatch.setattr(ctypes, "WinDLL", lambda 名称: 系统, raising=False)
    assert cmd禁止快速编辑() is None
    系统.GetStdHandle.assert_called_once_with(-10)
    if 目标 is None:
        系统.SetConsoleMode.assert_not_called()
    else:
        系统.SetConsoleMode.assert_called_once()
        句柄, 修改值 = 系统.SetConsoleMode.call_args.args
        assert 句柄.value == 15 and 修改值 == 目标


def test_缓存与导入(tmp_path):
    pytest.importorskip("ubelt")
    from pyefun.模块 import 通用实用函数 as 工具

    模块文件 = tmp_path / "测试导入示例.py"
    模块文件.write_text("常量=10", encoding="utf-8")
    assert 工具.导入包_从路径(str(模块文件)).常量 == 10
    assert 工具.取sha1("abc") == 工具.取哈希("abc")
    assert 工具.取文件哈希(模块文件) == 工具.取文件哈希(str(模块文件))
    assert 工具.查找可执行文件(sys.executable)

    @工具.内存缓存
    def 创建(名):
        return [名]

    class 演示:
        @工具.内存缓存方法
        def 创建(self, 名):
            return [名]

        @工具.内存缓存属性
        def 值(self):
            return object()

    对象 = 演示()
    assert 创建(1) is 创建(1)
    assert 对象.创建(2) is 对象.创建(2)
    assert 对象.值 is 对象.值
    assert 对象.值 is not 演示().值


def test_通用目录(monkeypatch, tmp_path):
    库 = pytest.importorskip("ubelt")
    from pyefun.模块 import 通用实用函数 as 工具

    assert 工具.系统_取用户数据目录()
    assert 工具.系统_取配置目录()
    assert 工具.系统_缓存目录()
    assert Path(工具.系统_取应用配置目录("示例")).name == "示例"
    assert Path(工具.系统_取应用缓存目录("示例")).name == "示例"
    monkeypatch.setattr(
        库.Path, "appdir", lambda 名称, *参数, type: 库.Path(tmp_path, type, 名称, *参数)
    )
    for 方法, 类型 in [
        (工具.系统_设置应用数据目录, "data"),
        (工具.系统_设置应用配置目录, "config"),
        (工具.系统_设置应用缓存目录, "cache"),
    ]:
        目录 = tmp_path / 类型 / "项目" / "子目录"
        assert 方法("项目", "子目录") == str(目录)
        assert 目录.is_dir()
    assert 工具.取缓存目录("项目") == 库.shrinkuser(str(tmp_path / "cache" / "项目"))


def test_显示与捕获(capsys):
    pytest.importorskip("ubelt")
    from pyefun.模块.进度显示 import 调试输出, 进度显示
    from pyefun.模块.通用实用函数 import 控制台

    终端 = 控制台()
    终端.开始()
    print("捕获")
    终端.停止()
    assert 终端.获取内容() == "捕获"
    assert 控制台(是否启用=False).获取内容() == ""
    调试输出({"结果": 1})
    进度 = 进度显示(总数=1)
    进度.开始()
    进度.附加输出("附加")
    进度.下一步()
    assert "附加" in 进度.取进度()
    进度.换行()
    进度.输出("换行")
    进度.完成()
    输出 = capsys.readouterr().out
    assert "结果" in 输出 and "换行" in 输出


def test_拒绝非模块文件(monkeypatch, tmp_path):
    from pyefun.模块.动态导包 import 导入模块

    monkeypatch.chdir(tmp_path)
    (tmp_path / "文本.txt").write_text("内容", encoding="utf8")
    assert 导入模块("*") == {}


def test_拒绝配置链接(monkeypatch, tmp_path):
    from pyefun.模块 import 苹果系统操作

    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setattr(Path, "is_symlink", lambda self: True)
    with pytest.raises(ValueError, match="符号链接"):
        苹果系统操作._配置路径("测试")


def test_协程池任务清理():
    from threading import Event

    完成 = Event()

    async def 等待():
        try:
            await asyncio.Event().wait()
        finally:
            完成.set()

    async def 异步任务():
        后台 = asyncio.create_task(等待())
        await asyncio.sleep(0)
        return 后台

    池 = 协程池()
    try:
        后台 = 池.投递任务(异步任务).result(timeout=5)
    finally:
        池.等待()
    assert 后台.cancelled()
    assert 完成.is_set()


def test_提交异常不占槽位(monkeypatch):
    池 = 协程池()
    try:
        with monkeypatch.context() as 临时:
            临时.setattr(池, "async_thread_pool_func", Mock(side_effect=RuntimeError("提交失败")))
            with pytest.raises(RuntimeError, match="提交失败"):
                池.投递任务2(str, 1)
            assert 池.running == 0
        assert 池.投递任务2(str, 2).result(timeout=5) == "2"
    finally:
        池.等待()


def test_扩展池提交异常():
    pytest.importorskip("gevent")
    from pyefun.模块.协程池Gevent import 协程池 as 扩展池

    池 = 扩展池(1)
    池.关闭()
    池.pool = Mock()
    池.pool.spawn.side_effect = RuntimeError("提交失败")
    with pytest.raises(RuntimeError, match="提交失败"):
        池.投递任务(str, 5)
    assert not 池.锁.locked()


def test_图表文件与显示分离(monkeypatch, tmp_path):
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path))
    pytest.importorskip("matplotlib")
    from pyefun.模块 import 图表

    显示 = Mock()
    monkeypatch.setattr(图表.plt, "show", 显示)
    配色 = ["red", "blue"]
    图例 = {"名称列表": ["A", "B"], "颜色列表": 配色}
    for 实例 in (
        图表.柱状图(**图例),
        图表.重叠柱状图(柱宽=0.5, **图例),
        图表.折线图(**图例),
        图表.横向柱状图(),
        图表.圆饼图(标签列表=["A", "B"], 数值列表=[1, 3], 颜色列表=配色),
    ):
        路径 = tmp_path / (type(实例).__name__ + ".png")
        返回 = 实例.生成(保存地址=str(路径))
        数据 = 返回[0] if isinstance(返回, tuple) else 返回
        assert 路径.read_bytes().startswith(b"\x89PNG") and 数据.startswith(b"\x89PNG")
    assert 显示.call_count == 5


def test_圆饼图默认数据(monkeypatch, tmp_path):
    """只核对默认标签和数值的传递，不要求系统提供特定中文字体。"""
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path))
    pytest.importorskip("matplotlib")
    from pyefun.模块 import 图表

    绘制 = Mock(return_value=([], [], []))
    monkeypatch.setattr(图表.plt, "pie", 绘制)
    图像, _, _ = 图表.圆饼图(显示图例=False).生成(显示=False)
    assert 图像.startswith(b"\x89PNG")
    assert 绘制.call_args.args == ([111, 222, 333],)
    assert 绘制.call_args.kwargs["labels"] == ["张三", "李四", "王五"]


def test_门店图表中文可读且导出PNG只绘制一次(tmp_path, monkeypatch):
    monkeypatch.setenv("MPLBACKEND", "Agg")
    pytest.importorskip("matplotlib")
    import warnings

    from matplotlib.figure import Figure
    from matplotlib.font_manager import fontManager

    from pyefun.模块 import 图表

    次数 = []
    保存 = Figure.savefig

    def 记录保存(画布, *参数, **选项):
        次数.append(画布)
        return 保存(画布, *参数, **选项)

    monkeypatch.setattr(Figure, "savefig", 记录保存)
    路径 = tmp_path / "门店 12 月.PNG"
    柱图 = 图表.柱状图(标题="销量", 标签列表=["春茶", "青梅"], 数值列表=[8, 5])
    with (
        图表.plt.rc_context({"font.family": ["DejaVu Sans"]}),
        warnings.catch_warnings(record=True) as 记录,
    ):
        warnings.simplefilter("always")
        结果 = 柱图.生成(保存地址=str(路径), 显示=False)
        assert 图表.plt.rcParams["font.family"] == ["DejaVu Sans"]
        if any(字体.name == "Noto Sans CJK SC" for 字体 in fontManager.ttflist):
            assert not [项 for 项 in 记录 if "Glyph" in str(项.message)]
    assert 路径.read_bytes() == 结果
    assert len(次数) == 1
    assert 次数[0].axes[0].title.get_fontfamily()[0] == "DejaVu Sans"

    图片 = tmp_path / "门店.jpg"
    assert 柱图.生成(保存地址=图片, 显示=False).startswith(b"\x89PNG")
    assert 图片.read_bytes().startswith(b"\xff\xd8")


@pytest.fixture
def 图表画布(monkeypatch):
    monkeypatch.setenv("MPLBACKEND", "Agg")
    pytest.importorskip("matplotlib")
    from pyefun.模块 import 图表

    画布 = []
    保存 = 图表._输出

    def 记录(图, 当前, *参数):
        画布.append(当前)
        return 保存(图, 当前, *参数)

    monkeypatch.setattr(图表, "_输出", 记录)
    return 图表, 画布


def test_小图自动排版后只绘制一次(图表画布, monkeypatch):
    from matplotlib.figure import Figure

    图表, 画布 = 图表画布
    绘制 = Figure.draw
    记录 = []

    def 记录绘制(当前, *参数, **选项):
        记录.append(当前)
        return 绘制(当前, *参数, **选项)

    monkeypatch.setattr(Figure, "draw", 记录绘制)
    with 图表.plt.rc_context(
        {"figure.autolayout": False, "figure.constrained_layout.use": False, "savefig.bbox": None}
    ):
        柱图 = 图表.柱状图(宽高=(4, 3), 标签列表=["A", "B"], 数值列表=[8, 5], 显示项目名称=False)
        assert 柱图.生成(显示=False)
    assert len(画布) == 1
    assert 记录 == 画布
    assert 画布[0].get_layout_engine() is None


@pytest.mark.parametrize("类型", ["横向柱状图", "柱状图", "重叠柱状图"])
@pytest.mark.parametrize(
    "数值", [[-0.01, 0, 0.02], [0, 0, 0], [0, -0.23, 0], [-750245.2, -835255.3, -9259.6]]
)
def test_小数零值和负金额标注都在画布内(图表画布, 类型, 数值):
    图表, 画布 = 图表画布
    实例 = getattr(图表, 类型)(
        宽高=(4, 3),
        标题="Report",
        横向标题="Items",
        纵向标题="Rate",
        标签列表=["A", "B", "C"],
        数值列表=数值,
        显示项目名称=False,
    )
    assert 实例.生成(显示=False)
    轴 = 画布[0].axes[0]
    assert [项.get_text() for 项 in 轴.texts] == list(map(str, 数值))
    for 项 in 轴.texts:
        范围 = 项.get_window_extent()
        assert 轴.bbox.contains((范围.x0 + 范围.x1) / 2, (范围.y0 + 范围.y1) / 2)
        assert not any(范围.overlaps(刻度.get_window_extent()) for 刻度 in 轴.get_yticklabels())
    for 项 in [*轴.texts, 轴.title, 轴.xaxis.label, 轴.yaxis.label]:
        范围 = 项.get_window_extent()
        assert 画布[0].bbox.contains(范围.x0, 范围.y0)
        assert 画布[0].bbox.contains(范围.x1, 范围.y1)


def test_重叠柱同高时仍能区分两组标注(图表画布):
    图表, 画布 = 图表画布
    实例 = 图表.重叠柱状图(标签列表=["A"], 数值列表=[45], 名称列表=["W1", "W2"])
    实例.加入新数值列表([45])
    assert 实例.生成(显示=False)
    轴 = 画布[0].axes[0]
    assert 轴.patches[0].get_x() == 轴.patches[1].get_x()
    assert [项.get_text() for 项 in 轴.texts] == ["45", "45"]
    assert 轴.texts[0].get_position()[0] < 轴.texts[1].get_position()[0]
