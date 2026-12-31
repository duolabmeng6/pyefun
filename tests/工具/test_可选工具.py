"""选装后可离线复验的工具。未安装的扩展单独显示为跳过。"""

import io
import time
from unittest.mock import Mock

import pytest


def test_二维码生成():
    pytest.importorskip("qrcode")
    from PIL import Image

    from pyefun.模块.二维码 import 二维码生成

    with Image.open(io.BytesIO(二维码生成("你好 祖国"))) as 图:
        assert 图.format == "PNG" and 图.width == 图.height


def test_二维码识别():
    pytest.importorskip("qrcode")
    pytest.importorskip("pyzbar.pyzbar", exc_type=ImportError)
    from pyefun.模块.二维码 import 二维码生成, 二维码识别

    assert 二维码识别(二维码生成("你好 祖国")) == "你好 祖国"
    assert 二维码识别(b"") == ""


def test_图表(monkeypatch, tmp_path):
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path))
    pytest.importorskip("matplotlib")
    from pyefun.模块 import 图表

    初始 = 图表.plt.get_fignums()
    参数 = {"宽高": (4, 3), "标签列表": ["A", "B"], "数值列表": [1, 3]}
    图像, 标签, 比例 = 图表.圆饼图(**参数).生成(显示=False)
    assert 图像.startswith(b"\x89PNG") and 标签 == ["A", "B"] and 比例 == ["25.00%", "75.00%"]
    for 图 in (图表.柱状图, 图表.重叠柱状图, 图表.横向柱状图, 图表.折线图):
        实例 = 图(显示项目名称=False, **参数)
        if 图 is not 图表.横向柱状图:
            实例.加入新数值列表([4, 2])
        assert 实例.生成(显示=False).startswith(b"\x89PNG")
    assert 图表.plt.get_fignums() == 初始


def test_协程扩展():
    pytest.importorskip("gevent")
    from pyefun.模块.协程池Gevent import 协程池

    池 = 协程池(1)
    try:
        结果 = []
        任务 = 池.投递任务(sum, [1, 2])
        池.设置任务结束回调函数(任务, 结果.append)
        池.等待协程完成任务([任务])
        池.等待()
        assert 任务.get() == 3
        assert 结果 == [3]
    finally:
        池.关闭()


@pytest.mark.parametrize("阻塞", [True, False])
def test_协程池没有回调时等待后也能立即查看结果(阻塞):
    gevent = pytest.importorskip("gevent")
    from pyefun.模块.协程池Gevent import 协程池

    池 = 协程池(1, 投递任务时阻塞=阻塞)
    try:
        with gevent.Timeout(5):
            任务 = 池.投递任务(sum, [3, 5])
            # 调用者稍后再查看，先让工作线程清空队列，不提前驱动 gevent 交付结果。
            截止 = time.monotonic() + 3
            while 池.已投递任务数量 and time.monotonic() < 截止:
                time.sleep(0.001)
            池.等待()
            assert 任务.ready() and 任务.successful()
            assert 任务.value == 8
    finally:
        池.关闭()


@pytest.mark.parametrize("阻塞", [True, False])
def test_协程池等待已完成任务的回调(阻塞):
    gevent = pytest.importorskip("gevent")
    from pyefun.模块.协程池Gevent import 协程池

    池 = 协程池(2, 投递任务时阻塞=阻塞)
    结果 = []
    try:
        with gevent.Timeout(5):
            任务 = 池.投递任务(str, 1)
            assert 任务.get() == "1"
            # 队列已经空了，此时登记的回调要等事件循环再次运行才会触发。
            池.设置任务结束回调函数(任务, 结果.append)
            池.设置任务结束回调函数(任务, lambda 值: 结果.append(值 + "号"))
            池.等待()
            assert 结果 == ["1", "1号"]
            失败 = 池.投递任务(int, "非数字")
            池.设置任务结束回调函数(失败, 结果.append)
            池.等待()
            with pytest.raises(ValueError):
                失败.get()
            assert 结果 == ["1", "1号"]
    finally:
        池.关闭()


def test_任务调度(monkeypatch):
    pytest.importorskip("apscheduler")
    from pyefun.模块.定时任务 import 时钟_一次性运行, 时钟_循环间隔模式

    调度 = Mock()
    monkeypatch.setattr("apscheduler.schedulers.background.BackgroundScheduler", 调度)
    时钟_一次性运行(True, str, (3,), 序号="1")
    assert 调度.return_value.add_job.call_args.kwargs["trigger"] == "date"
    时钟_循环间隔模式(True, str, (3,), seconds秒钟=20)
    assert 调度.return_value.add_job.call_args.kwargs["seconds"] == 20


def test_文件事件(capsys):
    pytest.importorskip("watchdog")
    from watchdog.events import FileMovedEvent

    from pyefun.模块.文件监控 import FileEventHandler

    FileEventHandler().dispatch(FileMovedEvent("a", "b"))
    assert capsys.readouterr().out == "file moved from a to b\n"
