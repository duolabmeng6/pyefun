"""用单调时钟记录分段耗时和总耗时。"""

from __future__ import annotations

import time
from datetime import datetime
from types import TracebackType
from typing import Self

__all__ = ["时间统计", "计时器"]


class 时间统计:
    """创建时开始计时。可用于 with 语句，指定名称后会打印分段和结束信息。"""

    def __init__(self, 名称: str = "") -> None:
        """创建计时器，同时开始总计时和第一段计时。

        Args:
            名称: 计时任务的名称。提供名称后，读取分段耗时和退出 with 时会打印对应结果。
        """
        self.名称 = 名称
        self.开始()
        self.zstart = self.start

    def __enter__(self) -> Self:
        """返回已开始计时的当前实例。"""
        return self

    def 开始(self) -> None:
        """重置当前分段，保留创建时的总计时起点。"""
        self.start = time.perf_counter()

    def 取耗时(self, 名称: str = "") -> int:
        """返回当前分段经过的整毫秒数，同时开始下一段计时。

        Args:
            名称: 这一分段的名称。传入非空名称时会连同耗时一起打印。
        """
        self.end = time.perf_counter()
        self.ms = int((self.end - self.start) * 1000)
        self.start = self.end
        if 名称:
            print(f"时间统计: {self.名称} {名称} {self.ms}ms")
        elif self.名称:
            print(f"时间统计: {self.名称} {self.ms}ms")
        return self.ms

    def 取总耗时(self) -> int:
        """返回创建以来经过的整毫秒数，不重置分段起点。"""
        self.end = time.perf_counter()
        self.ms = int((self.end - self.zstart) * 1000)
        return self.ms

    def 取毫秒(self) -> int:
        """结束当前分段，以整毫秒数返回该段耗时。"""
        return self.取耗时()

    def 取秒(self) -> float:
        """结束当前分段，以秒返回该段耗时，精确到毫秒。"""
        return self.取耗时() / 1000

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """若已命名则打印总耗时，让上下文异常继续传播。

        Args:
            exc_type: 由 with 语句传入的异常类型，正常结束时为 None。
            exc_val: 异常实例，正常结束时为 None。
            exc_tb: 异常对应的回溯，正常结束时为 None。
        """
        if self.名称:
            print(
                f"时间统计: {self.名称} 结束 {self.取总耗时()}ms {datetime.now():%Y-%m-%d %H:%M:%S}"
            )


def 计时器() -> 时间统计:
    """创建一个不自动打印计时结果的时间统计对象。"""
    return 时间统计()
