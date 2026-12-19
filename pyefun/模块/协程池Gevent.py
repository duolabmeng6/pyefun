"""基于 gevent 的线程池。调用者自行决定是否在程序入口使用 monkey.patch_all。"""

from collections.abc import Callable, Sequence
from typing import Any


class 协程池:
    """按给定上限并发执行函数，不在导入时修改整个进程的标准库行为。"""

    def __init__(self, 协程数量: int, 投递任务时阻塞: bool = True) -> None:
        from gevent.lock import BoundedSemaphore
        from gevent.threadpool import ThreadPool

        if 协程数量 < 1:
            raise ValueError("协程数量必须为正数")
        self.pool = ThreadPool(协程数量)
        self.投递任务时阻塞 = 投递任务时阻塞
        self.最大线程数量 = 协程数量
        self.锁 = BoundedSemaphore(协程数量)

    @property
    def 已投递任务数量(self) -> int:
        """返回尚未完成的工作数量。"""
        return len(self.pool)

    def 等待协程完成任务(self, 任务列表: Sequence) -> None:
        """等待传入的任务列表全部结束。"""
        import gevent

        gevent.joinall(任务列表)

    def 投递任务(self, 任务函数: Callable, *args: Any, **kwargs: Any) -> Any:
        """提交工作并返回可通过 get 取值的 gevent 结果对象。"""
        if not self.投递任务时阻塞:
            return self.pool.spawn(任务函数, *args, **kwargs)
        self.锁.acquire()
        try:
            job = self.pool.spawn(任务函数, *args, **kwargs)
        except BaseException:
            self.锁.release()
            raise
        job.rawlink(lambda _: self.锁.release())
        return job

    def 设置任务结束回调函数(self, future: Any, 回调函数: Callable) -> None:
        """成功时以返回值调用回调。"""
        future.rawlink(lambda job: 回调函数(job.get()) if job.successful() else None)

    def 等待(self) -> None:
        """等待所有任务完成。"""
        self.pool.join()

    def 关闭(self) -> None:
        """关闭线程池。"""
        self.pool.kill()
