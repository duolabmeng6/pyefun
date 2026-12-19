"""验证下载任务、协程计数与输出捕获在任意操作序列上的不变量。"""

import sys
from itertools import accumulate
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import current_thread
from unittest.mock import MagicMock, Mock, call, patch

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun.模块.aria2文件下载 import Aria2Rpc
from pyefun.模块.协程池 import 协程池
from pyefun.模块.文件下载 import 下载文件
from pyefun.模块.自动化模块 import 自动化模块


@given(st.lists(st.binary(max_size=256), max_size=10), st.booleans())
@example([b"", b"abc", b"de"], False)
@example([b"a", b"", b"b"], True)
@example([b"a" * 10240, b"b" * 8192], True)
@settings(max_examples=40)
def test_进度随已写入字节单调增长且不受空块影响(分片, 已知长度):
    内容 = b"".join(分片)
    响应 = MagicMock()
    响应.__enter__.return_value = 响应
    响应.iter_content.return_value = 分片
    响应.headers = {"content-length": str(len(内容))} if 已知长度 else {}
    进度 = []
    with TemporaryDirectory() as 临时, patch("requests.get", return_value=响应):
        文件 = Path(临时) / "数据"
        assert 下载文件("模拟", 文件, lambda *数据: 进度.append(数据))
        assert 文件.read_bytes() == 内容
    非空计数 = list(accumulate(len(块) for 块 in 分片 if 块))
    assert len(进度) == len(非空计数)
    for (百分比, 已下载, 总量, 速率, 剩余), 累计 in zip(进度, 非空计数, strict=True):
        assert 百分比 == (累计 * 100 // len(内容) if 已知长度 else 0)
        assert 已下载 == round(累计 / 2**20, 2)
        assert 总量 == (round(len(内容) / 2**20, 2) if 已知长度 else 0)
        assert 速率 >= 0 and 剩余 >= 0
        if not 已知长度 or 累计 == len(内容):
            assert 剩余 == 0


@given(st.binary(max_size=128), st.integers(min_value=400, max_value=599))
@settings(max_examples=25)
def test_下载状态失败不覆盖旧目标(旧内容, 状态):
    响应 = MagicMock()
    响应.__enter__.return_value = 响应
    响应.raise_for_status.side_effect = OSError(f"HTTP {状态}")
    with TemporaryDirectory() as 临时, patch("requests.get", return_value=响应):
        文件 = Path(临时) / "资料"
        文件.write_bytes(旧内容)
        回调 = Mock()
        with pytest.raises(OSError, match=str(状态)):
            下载文件("模拟", 文件, 回调)
        assert 文件.read_bytes() == 旧内容
        回调.assert_not_called()
        响应.iter_content.assert_not_called()


@given(st.lists(st.one_of(st.none(), st.integers(0, 7)), min_size=1, max_size=16))
@example([0, 0, 1, None, 2])
def test_aria2指定编号只移除一条记录(操作):
    存量 = set(range(8))
    RPC = Aria2Rpc()
    RPC.server = Mock()
    单条 = getattr(RPC.server, "aria2.removeDownloadResult")
    单条.side_effect = lambda 编号: 存量.discard(int(编号))
    全部 = getattr(RPC.server, "aria2.purgeDownloadResult")
    全部.side_effect = 存量.clear
    for 编号 in 操作:
        之前 = 存量.copy()
        if 编号 is None:
            RPC.purge_result()
            assert not 存量
        else:
            RPC.purge_result(gid=str(编号))
            assert 存量 == 之前 - {编号}
    assert 全部.call_count == 操作.count(None)
    assert 单条.call_count == len(操作) - 操作.count(None)


@given(
    st.lists(st.tuples(st.booleans(), st.integers(-5, 5)), min_size=1, max_size=12),
    st.integers(1, 3),
)
@example([(True, 0), (False, 0), (True, 1)], 1)
@settings(max_examples=20)
def test_混合同步异步任务的失败也计入完成数(输入, 上限):
    工作线程 = []

    def 同步(值):
        工作线程.append(current_thread())
        return 12 // 值

    async def 异步(值):
        return 同步(值)

    池 = 协程池(上限, 投递任务时阻塞=False, 线程池数量=1)
    try:
        列表 = [
            池.投递任务(异步, 值) if 异步标记 else 池.投递任务2(同步, 值) for 异步标记, 值 in 输入
        ]
        for 任务, (_, 值) in zip(列表, 输入, strict=True):
            if 值:
                assert 任务.result(timeout=5) == 12 // 值
            else:
                with pytest.raises(ZeroDivisionError):
                    任务.result(timeout=5)
    finally:
        池.等待()
    assert len(工作线程) == len(输入)
    assert all(not 线程.is_alive() for 线程 in 工作线程)
    with pytest.raises(RuntimeError):
        池.投递任务2(同步, 1)
    assert 池.running == 0
    assert 池.task_progress(len(输入)) == 100
    assert 池.task_progress(2 * len(输入)) == 50


@given(st.lists(st.lists(st.text(max_size=25), min_size=2, max_size=5), min_size=2, max_size=4))
@example([["第一段", "第二段"], ["另起", "一轮"]])
def test_控制台手动捕获复用时不丢失本轮内容(轮次):
    pytest.importorskip("ubelt")
    from pyefun.模块.通用实用函数 import 控制台

    日志 = 控制台()
    原输出 = sys.stdout
    for 各段 in 轮次:
        日志.开始()
        try:
            for 文本 in 各段:
                print(文本)
        finally:
            日志.停止()
        assert sys.stdout is 原输出
        assert 日志.获取内容() == "\n".join(各段).strip()


坐标 = st.integers(-4000, 4000)
操作项 = st.tuples(st.sampled_from(("左键", "右键", "键盘")), st.booleans(), 坐标, 坐标)


@given(st.lists(操作项, min_size=1, max_size=12))
@example([("左键", True, 1, 2), ("右键", False, -4, 2), ("键盘", False, 0, 0)])
@settings(max_examples=35)
def test_按下和弹起严格按序转发到桌面替身(操作):
    后端 = Mock()
    预期 = []
    with patch.dict(sys.modules, {"pyautogui": 后端}):
        桌面 = 自动化模块()
        for 输入, 按下, x, y in 操作:
            动作 = "按下" if 按下 else "弹起"
            if 输入 == "键盘":
                键名 = ("enter", "a", "shift")[x % 3]
                getattr(桌面, "键盘" + 动作)(键名)
                预期.append(call.keyDown(键名) if 按下 else call.keyUp(键名))
            else:
                getattr(桌面, "鼠标" + 输入 + 动作)(x, y)
                按键 = {"button": "right"} if 输入 == "右键" else {}
                预期.append((call.mouseDown if 按下 else call.mouseUp)(x, y, **按键))
    assert 后端.mock_calls == 预期


@given(坐标, 坐标, st.integers(1, 200), st.integers(1, 200))
@example(-2, -1, 5, 3)
@settings(max_examples=35)
def test_直接找图与区域换算得到同一点(左, 上, 宽, 高):
    区域 = (左, 上, 宽, 高)
    后端 = Mock()
    后端.locateOnScreen.return_value = 区域
    后端.locateCenterOnScreen.return_value = (左 + 宽 // 2, 上 + 高 // 2)
    后端.center.side_effect = lambda 框: ((框[0] * 2 + 框[2]) // 2, (框[1] * 2 + 框[3]) // 2)
    with patch.dict(sys.modules, {"pyautogui": 后端}):
        桌面 = 自动化模块()
        assert 桌面.找图_中心点坐标("图") == 桌面.获取中心点位置(桌面.找图("图"))
    assert 后端.mock_calls == [
        call.locateCenterOnScreen("图"),
        call.locateOnScreen("图"),
        call.center(区域),
    ]
