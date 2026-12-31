"""基于 gevent 的线程池。调用者自行决定是否在程序入口使用 monkey.patch_all。

需要 `pyefun[tools]`。
"""

from collections.abc import Callable, Sequence
from typing import Any


class 协程池:
    """按给定上限并发执行函数，不在导入时修改整个进程的标准库行为。"""

    def __init__(self, 协程数量: int, 投递任务时阻塞: bool = True) -> None:
        """创建 gevent 线程池并设置提交策略。

        Args:
            协程数量: gevent 线程池可同时执行的任务数上限，至少为 1。
            投递任务时阻塞: 为 True 时，提交前先等待空闲名额。为 False 时直接调用线程池的 spawn。

        Raises:
            ValueError: 协程数量小于 1。
        """
        from gevent.lock import BoundedSemaphore
        from gevent.threadpool import ThreadPool

        if 协程数量 < 1:
            raise ValueError("协程数量必须为正数")
        self.pool = ThreadPool(协程数量)
        self.投递任务时阻塞 = 投递任务时阻塞
        self.最大线程数量 = 协程数量
        self.锁 = BoundedSemaphore(协程数量)
        self._待回调: set = set()

    @property
    def 已投递任务数量(self) -> int:
        """返回尚未完成的工作数量。"""
        return len(self.pool)

    def 等待协程完成任务(self, 任务列表: Sequence) -> None:
        """等待传入的任务列表全部结束。

        Args:
            任务列表: 传给 gevent.joinall 的任务序列，例如多次调用 `投递任务` 得到的结果对象列表。
        """
        import gevent

        gevent.joinall(任务列表)

    def 投递任务(self, 任务函数: Callable, *args: Any, **kwargs: Any) -> Any:
        """提交工作并返回可通过 get 取值的 gevent 结果对象。

        Args:
            任务函数: 在线程中调用的同步函数。
            args: 按顺序传给任务函数的位置参数。
            kwargs: 按名称传给任务函数的关键字参数。

        Returns:
            用 `get()` 读取结果，任务失败时会重新抛出异常。
        """
        阻塞 = self.投递任务时阻塞
        if 阻塞:
            self.锁.acquire()
        try:
            job = self.pool.spawn(任务函数, *args, **kwargs)
        except BaseException:
            if 阻塞:
                self.锁.release()
            raise
        # 即使用户不设回调，等待时也要让事件循环把结果写入 AsyncResult。
        self._待回调.add(job)
        job.rawlink(self._归还名额 if 阻塞 else self._待回调.discard)
        return job

    def _归还名额(self, 任务: Any) -> None:
        self._待回调.discard(任务)
        self.锁.release()

    def 设置任务结束回调函数(self, future: Any, 回调函数: Callable) -> None:
        """成功时以返回值调用回调。

        Args:
            future: 调用 `投递任务` 得到的 gevent 结果对象。
            回调函数: 接收一个成功结果的函数。任务失败时不调用。
        """

        def 交付(任务):
            self._待回调.discard(任务)
            if 任务.successful():
                回调函数(任务.get())

        future.rawlink(交付)
        self._待回调.add(future)

    def 等待(self) -> None:
        """等待所有任务完成，并等已登记的成功回调执行完毕。"""
        # 工作线程清空队列时，事件循环可能还没来得及交付结果。
        while self._待回调:
            self.等待协程完成任务(tuple(self._待回调))
        self.pool.join()

    def 关闭(self) -> None:
        """关闭线程池。"""
        self.pool.kill()
