"""验证毫秒调度、停止和取消行为。"""

from threading import Event
from unittest.mock import patch

import pytest

from pyefun.核心支持库.时钟 import 时钟, 时钟周期事件


def test_毫秒周期与回调停止():
    次数 = []

    def 回调():
        次数.append(len(次数))
        return len(次数) < 3

    任务 = 时钟(回调, 时钟周期=2)
    try:
        assert 任务.interval == 0.002
        任务.join(timeout=2)
        assert not 任务.is_alive()
        assert 次数 == [0, 1, 2]
    finally:
        任务.cancel()


def test_取消正在执行的周期任务():
    开始 = Event()
    放行 = Event()
    次数 = []

    def 回调():
        次数.append(1)
        开始.set()
        放行.wait(timeout=2)
        return True

    任务 = 时钟(回调, 1)
    try:
        assert 开始.wait(timeout=2)
    finally:
        任务.cancel()
        放行.set()
        任务.join(timeout=2)
    assert not 任务.is_alive()
    assert 次数 == [1]


def test_装饰器注册并保留原函数():
    with patch("pyefun.核心支持库.时钟.时钟") as 启动:

        @时钟周期事件(时钟周期=1000)
        def 任务():
            return False

        启动.assert_called_once_with(任务, 1000)
        assert 任务() is False


@pytest.mark.parametrize("周期", [0, -1, float("inf"), float("nan")])
def test_非法周期(周期):
    with pytest.raises(ValueError):
        时钟(lambda: False, 周期)


def test_旧版数字零停止():
    次数 = []

    def 回调():
        次数.append(1)
        return 0

    任务 = 时钟(回调, 1)
    try:
        任务.join(timeout=2)
        assert 次数 == [1]
        assert not 任务.is_alive()
    finally:
        任务.cancel()
