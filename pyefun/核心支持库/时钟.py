"""在单独线程中按毫秒周期执行无参回调。"""

from __future__ import annotations

from collections.abc import Callable
from math import isfinite
from threading import Timer
from typing import TypeVar

__all__ = ["时钟", "时钟周期事件"]

_回调 = TypeVar("_回调", bound=Callable[[], object])


class _周期时钟(Timer):
    """用同一线程和取消信号执行全部轮次，避免重复创建线程。"""

    def run(self) -> None:
        try:
            while not self.finished.wait(self.interval):
                if self.function() == 0:  # 兼容旧版 False 和数值零，None 仍继续。
                    break
        finally:
            self.finished.set()


def 时钟(func: Callable[[], object], 时钟周期: float) -> Timer:
    """在独立线程中周期性调用函数，每次执行结束后再开始计时。

    Args:
        func: 无参回调，在独立线程中执行。返回 False 或数值 0 时停止，返回 None 时继续。
        时钟周期: 两次执行之间等待的毫秒数，首次执行前也会等待。

    Returns:
        已启动的定时器。调用 `cancel()` 取消后续调度，正在运行的回调会正常结束。

    Raises:
        ValueError: 周期小于等于 0，或为无穷大、非数等非有限值。
    """
    if not isfinite(时钟周期) or 时钟周期 <= 0:
        raise ValueError("时钟周期必须是有限的正毫秒数")
    timer = _周期时钟(时钟周期 / 1000, func)
    timer.start()
    return timer


def 时钟周期事件(时钟周期: float) -> Callable[[_回调], _回调]:
    """装饰无参函数时启动时钟，并保留原函数。回调返回 False 或数值 0 即停止。

    Args:
        时钟周期: 每轮等待的毫秒数，必须为有限正数。

    Returns:
        装饰器会在函数定义时启动定时器。需要手动取消时可直接使用 `时钟`。
    """

    def 注册(func: _回调) -> _回调:
        时钟(func, 时钟周期)
        return func

    return 注册
