"""为同步调用方提供运行在专用线程中的 asyncio 事件循环。"""

import asyncio
import queue
from collections import deque
from collections.abc import Awaitable, Callable
from concurrent.futures import Future, ThreadPoolExecutor
from threading import BoundedSemaphore, Condition, Lock, Thread, current_thread
from typing import Any


class 协程池:
    """并发执行异步函数和阻塞函数。提交完毕后须从池外调用等待以释放资源。

    可传入尚未运行的事件循环，池结束时由调用者负责关闭该循环。
    投递任务时阻塞为真时，超过并发上限的异步提交会等待可用槽位。
    """

    def __init__(
        self,
        协程数量: int = 1,
        投递任务时阻塞: bool = True,
        线程池数量: int | None = None,
        loop: asyncio.AbstractEventLoop | None = None,
    ) -> None:
        """启动专用事件循环线程，并创建执行阻塞工作的线程池。

        Args:
            协程数量: 异步任务和线程任务共用的并发上限，至少为 1。
            投递任务时阻塞: 为 True 时，`投递任务` 在提交名额用完后等待。为 False 时允许先排队。
            线程池数量: 执行阻塞函数的线程数上限。省略时使用 ThreadPoolExecutor 的默认值。
            loop: 尚未关闭且未运行的事件循环。传 None 时新建，传入已有循环时由调用方负责最终关闭。

        Raises:
            ValueError: 协程数或指定的线程数小于 1，或传入的循环正在运行或已关闭。
        """
        if 协程数量 < 1:
            raise ValueError("协程数量必须为正数")
        self._待办: deque[Any] = deque()
        self._已结束 = 0
        self._状态 = Condition()
        self._关闭锁 = Lock()
        self._owned = loop is None
        self._closed = False
        self.semaphore = asyncio.Semaphore(协程数量)
        self.投递任务时阻塞 = 投递任务时阻塞
        self.最大线程数量 = 协程数量
        self._slots = BoundedSemaphore(协程数量)
        self._loop, self._loop_thread, self._thread_pool = self.start_loop(loop, 线程池数量)

    @staticmethod
    def task_create() -> tuple[queue.Queue, queue.Queue, list]:
        """创建待处理任务队列、完成计数队列和兼容的进度列表。"""
        return queue.Queue(), queue.Queue(), []

    def task_add(self, item: Any = 1) -> None:
        """登记一个任务，手工调用时须与 task_done 成对使用。

        Args:
            item: 加入队列的占位值。每次调用只增加一个待完成任务，与值的大小无关。
        """
        self._待办.append(item)

    def task_done(self, fn: Future | None) -> None:
        """更新完成计数，并通知等待线程。

        Args:
            fn: 完成回调收到的 Future。手工登记的任务可传 None，此处不读取任务结果。

        Raises:
            Empty: 没有尚待完成的任务，检查是否重复调用。
        """
        with self._状态:
            if not self._待办:
                raise queue.Empty
            # 占位对象到离开锁后再释放，已结束任务只累计数量。
            _占位 = self._待办.popleft()
            self._已结束 += 1
            if self._closed and not self._待办:
                self._状态.notify_all()

    def task_progress(self, total: int) -> int:
        """返回已结束任务占总量的整数百分比，包括失败或取消的任务。

        Args:
            total: 计算进度时作为分母的任务总数，应包含已结束的任务。

        Returns:
            0 到 100 的整数，舍去小数部分，最高为 100。

        Raises:
            ValueError: 总数小于或等于 0。
        """
        if total <= 0:
            raise ValueError("总任务数必须为正数")
        return min(100, self._已结束 * 100 // total)

    def get_task(self) -> set[asyncio.Task]:
        """返回事件循环内未完成的任务集合。"""
        return asyncio.all_tasks(self._loop)

    def 等待(self) -> None:
        """等待所有提交的任务结束并关闭池。任务异常由对应 Future.result() 抛出。

        Raises:
            RuntimeError: 在池自身的事件循环线程内调用等待。
        """
        if current_thread() is self._loop_thread:
            raise RuntimeError("请从协程池外等待")
        # _closed 只表示停止接单。其他等待者也要等首个调用方收完结果、释放资源。
        with self._关闭锁:
            with self._状态:
                if self._closed:
                    return
                self._closed = True
                self._状态.wait_for(lambda: not self._待办)
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._loop_thread.join()
            self._thread_pool.shutdown()
            if self._owned:
                self._loop.close()

    @property
    def running(self) -> int:
        """返回尚未完成的任务数。"""
        return len(self._待办)

    @property
    def 已投递任务数量(self) -> int:
        """返回尚未完成的提交数量。"""
        return self.running

    @staticmethod
    def _start_thread_loop(loop: asyncio.AbstractEventLoop) -> None:
        """在线程中运行事件循环，停止时清理尚未退出的子任务。"""
        asyncio.set_event_loop(loop)
        try:
            loop.run_forever()
            未结束 = asyncio.all_tasks(loop)
            for 任务 in 未结束:
                任务.cancel()
            if 未结束:
                loop.run_until_complete(asyncio.gather(*未结束, return_exceptions=True))
            loop.run_until_complete(loop.shutdown_asyncgens())
        finally:
            asyncio.set_event_loop(None)

    def start_loop(
        self, loop: asyncio.AbstractEventLoop | None, pool_maxsize: int | None = None
    ) -> tuple[asyncio.AbstractEventLoop, Thread, ThreadPoolExecutor]:
        """启动专用循环线程。阻塞工作另用线程池，避免单线程配置下死锁。

        Args:
            loop: 尚未关闭且未运行的事件循环。传 None 时新建，传入已有循环时由调用方负责最终关闭。
            pool_maxsize: 执行阻塞函数的线程数上限。省略时使用 ThreadPoolExecutor 的默认值。

        Returns:
            依次返回事件循环、已启动的守护线程和线程池。构造时已自动调用，无需再次启动。

        Raises:
            ValueError: 事件循环已关闭、正在运行或线程数小于 1。
        """
        if loop is not None and (loop.is_closed() or loop.is_running()):
            raise ValueError("需要可启动的事件循环")
        thread_pool = ThreadPoolExecutor(pool_maxsize)
        loop = loop or asyncio.new_event_loop()
        thread = Thread(target=self._start_thread_loop, args=(loop,), daemon=True)
        thread.start()
        return loop, thread, thread_pool

    def stop_loop(self, loop_time: float = 1) -> None:
        """在任务结束后关闭池。兼容参数 loop_time 已无需轮询。

        Args:
            loop_time: 为兼容旧调用保留，当前不会按此间隔休眠或设置等待超时。
        """
        self.等待()

    def 释放线程(self, loop_time: float = 1) -> None:
        """等待任务并释放循环及线程池。

        Args:
            loop_time: 为兼容旧调用保留，当前不会按此间隔休眠或设置等待超时。
        """
        self.stop_loop(loop_time)

    async def async_semaphore_func(self, func: Awaitable) -> Any:
        """在并发限制内等待异步结果。

        Args:
            func: 已经创建的可等待对象，例如调用异步函数得到的协程。

        Returns:
            等待该对象完成后得到的结果，出错时传播原异常。
        """
        async with self.semaphore:
            return await func

    async def async_thread_pool_func(
        self, block_func: Callable, *args: Any, thread_pool: bool = True
    ) -> Any:
        """在当前池或循环默认线程池内运行阻塞函数。

        Args:
            block_func: 交给线程执行的同步函数。
            args: 按顺序传给任务函数的位置参数。
            thread_pool: 为 True 时使用池自建的线程池，为 False 时使用事件循环的默认执行器。

        Returns:
            阻塞函数的返回值，执行失败时传播原异常。
        """
        async with self.semaphore:
            return await self._loop.run_in_executor(
                self._thread_pool if thread_pool else None, block_func, *args
            )

    def _submit(self, func: Callable, *args: Any, **kwds: Any) -> Future:
        """提交前登记任务，异常或取消时同样归还槽位。"""
        # 关闭检查和登记必须同步，避免等待线程在两者之间停掉循环。
        with self._状态:
            if self._closed:
                raise RuntimeError("协程池已关闭")
            self.task_add()
        try:
            future = asyncio.run_coroutine_threadsafe(func(*args, **kwds), self._loop)
        except BaseException:
            self.task_done(None)
            raise
        future.add_done_callback(self.task_done)
        return future

    def 投递任务(self, func: Callable[..., Awaitable], *args: Any, **kwds: Any) -> Future:
        """提交异步函数并返回 concurrent.futures.Future。

        Args:
            func: 调用后返回可等待对象的函数。请传函数本身，池会在有并发名额时调用它。
            args: 按顺序传给任务函数的位置参数。
            kwds: 按名称传给任务函数的关键字参数。

        Returns:
            通过 `result()` 取得任务返回值或重新抛出异常。

        Raises:
            RuntimeError: 协程池已经关闭。

        Examples:
            from pyefun.模块.协程池 import 协程池

            async def 计算总价(单价, 数量):
                return 单价 * 数量

            池 = 协程池(协程数量=2)
            try:
                订单 = 池.投递任务(计算总价, 8, 数量=3)
                assert 订单.result() == 24
            finally:
                池.等待()
        """

        async def 执行() -> Any:
            """获得槽位后才创建用户协程，避免取消时留下未等待的对象。"""
            async with self.semaphore:
                return await func(*args, **kwds)

        if not self.投递任务时阻塞:
            return self._submit(执行)
        self._slots.acquire()
        try:
            future = self._submit(执行)
        except BaseException:
            self._slots.release()
            raise
        future.add_done_callback(lambda _: self._slots.release())
        return future

    def 设置任务结束回调函数(self, future: Future, 回调函数: Callable) -> None:
        """成功时将结果交给回调，取消或异常时跳过。

        Args:
            future: 由 `投递任务` 或 `投递任务2` 返回的 Future。
            回调函数: 接收一个成功结果的函数。任务失败时不调用。
        """

        def 回调(已结束: Future) -> None:
            """保留原 Future 中的异常，仅转发成功结果。"""
            if not 已结束.cancelled() and 已结束.exception() is None:
                回调函数(已结束.result())

        future.add_done_callback(回调)

    def 投递任务2(self, func: Callable, *args: Any) -> Future:
        """在线程池执行阻塞函数，立即返回 Future。

        Args:
            func: 在工作线程中调用的同步函数。
            args: 按顺序传给任务函数的位置参数。

        Returns:
            通过 `result()` 取得函数的返回值或重新抛出异常。

        Raises:
            RuntimeError: 协程池已经关闭。
        """
        return self._submit(self.async_thread_pool_func, func, *args)
