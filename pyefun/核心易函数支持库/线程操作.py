"""线程、线程同步和任务池。等待超时不会终止线程。"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any, Literal

from ..核心支持库.公用函数 import 异常处理返回类型逻辑型


@异常处理返回类型逻辑型
def 启动线程(
    函数名: Callable[..., Any], 参数: Iterable[Any] = (), 跟随主线程结束: bool = False
) -> threading.Thread:
    """在新线程中按位置参数调用函数，任务内部的异常由 threading 处理。

    Args:
        函数名: 在线程内执行的可调用对象。传入函数本身。
        参数: 会按顺序展开为位置参数。传单个值时可写成 `(值,)`。
        跟随主线程结束: 设为 True 会创建守护线程，主程序退出时可能来不及完成任务。

    Returns:
        启动成功返回线程对象，可调用 `join()` 等待。启动失败返回 False。
    """
    对象 = threading.Thread(target=函数名, args=tuple(参数), daemon=跟随主线程结束)
    对象.start()
    return 对象


class 互斥锁:
    """一次只允许一个线程进入。同一线程重复进入会阻塞，请在 finally 中退出。"""

    def __init__(self) -> None:
        """创建尚未上锁的互斥锁。"""
        self.lock = threading.Lock()

    @异常处理返回类型逻辑型
    def 进入(self) -> None:
        """阻塞直到取得锁，出错时返回 False。"""
        self.lock.acquire()

    @异常处理返回类型逻辑型
    def 退出(self) -> None:
        """释放一次锁，锁未持有时返回 False。"""
        self.lock.release()


class 递归锁:
    """允许持锁线程重复进入，必须由它退出相同次数后其他线程才能进入。"""

    def __init__(self) -> None:
        """创建未被持有的可重入锁。"""
        self.lock = threading.RLock()

    @异常处理返回类型逻辑型
    def 进入(self) -> None:
        """等待并取得锁，当前线程已持锁时直接增加进入次数。"""
        self.lock.acquire()

    @异常处理返回类型逻辑型
    def 退出(self) -> None:
        """减少一次持锁计数。当前线程未持有该锁时返回 False。"""
        self.lock.release()


class 信号量:
    """有界信号量，每次进入消耗一个名额，退出归还。"""

    def __init__(self, 数量: int = 1) -> None:
        """创建有界信号量。

        Args:
            数量: 允许同时进入的名额上限。设为 0 会让所有调用者等待。

        Raises:
            ValueError: 名额为负数。
        """
        self.lock = threading.BoundedSemaphore(数量)

    @异常处理返回类型逻辑型
    def 进入(self) -> None:
        """阻塞直到取得一个名额。"""
        self.lock.acquire()

    @异常处理返回类型逻辑型
    def 退出(self) -> None:
        """归还一个名额，超过初始数量时返回 False。"""
        self.lock.release()


class 事件锁:
    """控制多个线程同时通行，初始为堵塞状态。"""

    def __init__(self) -> None:
        """创建未设置的事件。"""
        self.lock = threading.Event()

    @异常处理返回类型逻辑型
    def 通行(self) -> None:
        """唤醒所有等待者，在再次堵塞前保持通行。"""
        self.lock.set()

    @异常处理返回类型逻辑型
    def 堵塞(self) -> None:
        """将事件恢复到堵塞状态。"""
        self.lock.clear()

    @异常处理返回类型逻辑型
    def 等待(self) -> None:
        """等待事件通行。已处于通行状态时立即返回。"""
        self.lock.wait()


class 线程:
    """统一记录并等待通过本实例启动的线程。"""

    def __init__(self) -> None:
        """初始化当前实例独立的线程列表。"""
        self.__线程列表: list[threading.Thread] = []

    def 启动线程(
        self, 函数名: Callable[..., Any], 参数: Iterable[Any] = (), 跟随主线程结束: bool = False
    ) -> threading.Thread | Literal[False]:
        """启动并登记线程，启动失败时返回 False。

        Args:
            函数名: 在线程内执行的可调用对象。传入函数本身。
            参数: 会按顺序展开为位置参数。传单个值时可写成 `(值,)`。
            跟随主线程结束: 设为 True 会创建守护线程，主程序退出时可能来不及完成任务。

        Examples:
            from pyefun.并发 import 线程

            任务组 = 线程()
            结果 = []
            任务组.启动线程(结果.append, 参数=("完成",))
            全部结束 = 任务组.等待线程结束()
            assert 全部结束
            assert 结果 == ["完成"]
        """
        对象 = 启动线程(函数名, 参数, 跟随主线程结束)
        if 对象 is not False:
            self.__线程列表.append(对象)
        return 对象

    @异常处理返回类型逻辑型
    def 等待线程结束(self, 最长等待时间: float = 0) -> bool:
        """依次等待本实例登记的线程。超时不会强制停止线程。

        Args:
            最长等待时间: 每个线程可等待的秒数，0 或负数表示不限时。实际总耗时可能超过此值。

        Returns:
            全部结束返回 True。仍有活动线程或等待出错则返回 False。
        """
        for 对象 in self.__线程列表:
            对象.join(最长等待时间 if 最长等待时间 > 0 else None)
        return self.取运行的线程数() == 0

    @异常处理返回类型逻辑型
    def 取运行中的线程对象(self) -> list[threading.Thread]:
        """返回当前进程全部活动线程，包含其他实例创建的线程。"""
        return 线程_取所有活动对象()

    @异常处理返回类型逻辑型
    def 线程是否在运行(self, 线程对象: threading.Thread) -> bool:
        """判断指定线程是否已启动且尚未结束。

        Args:
            线程对象: 待检查的 `threading.Thread` 实例，例如 `启动线程` 成功时的返回值。
        """
        return 线程对象.is_alive()

    @异常处理返回类型逻辑型
    def 取运行的线程数(self) -> int:
        """移除已结束的记录，仅统计本实例仍在运行的线程。"""
        self.__线程列表 = [对象 for 对象 in self.__线程列表 if 对象.is_alive()]
        return len(self.__线程列表)


def 线程_取活动对象数() -> int:
    """返回当前进程的活动线程数。"""
    return threading.active_count()


def 线程_取当前线程() -> threading.Thread:
    """返回调用本函数的线程对象。"""
    return threading.current_thread()


def 线程_取线程标识符() -> int:
    """返回当前线程标识符，线程结束后该值可被复用。"""
    return threading.get_ident()


def 线程_取所有活动对象() -> list[threading.Thread]:
    """列出当前进程中的活动线程，包括主线程和守护线程。"""
    return threading.enumerate()


def 线程_取主线程() -> threading.Thread:
    """返回当前进程的主线程。"""
    return threading.main_thread()


def 取当前线程名称() -> str:
    """返回调用方线程的名称。"""
    return threading.current_thread().name


class _任务限额:
    """在线程池和进程池中限制尚未完成的任务数，避免独立检查与等待导致丢失唤醒。"""

    def __init__(self, 上限: int) -> None:
        self._上限 = 上限
        self._条件 = threading.Condition()
        self._关闭 = False
        self.数量 = 0

    def 占用(self) -> None:
        """容量耗尽时等待。池关闭后拒绝新任务。"""
        with self._条件:
            self._条件.wait_for(lambda: self._关闭 or self.数量 < self._上限)
            if self._关闭:
                raise RuntimeError("任务池已关闭")
            self.数量 += 1

    def 归还(self) -> None:
        """任务完成、失败、被取消或投递失败时都要归还名额。"""
        with self._条件:
            self.数量 -= 1
            self._条件.notify()

    def 关闭(self) -> None:
        """池关闭时唤醒所有仍在投递的线程。"""
        with self._条件:
            self._关闭 = True
            self._条件.notify_all()


class 线程池(ThreadPoolExecutor):
    """复用工作线程。可通过 with 上下文或等待方法关闭线程池。

    阻塞投递时，同时未完成的单个任务数不能超过最大线程数量。
    避免从占满线程的任务中向同一阻塞池再次投递，这可能导致死锁。
    """

    def __init__(
        self,
        最大线程数量: int,
        投递任务时阻塞: bool = True,
        线程名称前缀: str = "",
        线程初始化函数: Callable[..., Any] | None = None,
        初始化函数参数: Iterable[Any] = (),
    ) -> None:
        """创建工作池，每个工作线程启动时调用一次可选的初始化函数。

        Args:
            最大线程数量: 允许同时执行任务的工作线程上限。
            投递任务时阻塞: 设为 True 时，未完成的单个投递任务数达到线程上限就暂停提交，直到有空位。
            线程名称前缀: 工作线程名称的开头，便于在日志中辨别线程池。
            线程初始化函数: 每个工作线程首次执行任务前调用的函数。
            初始化函数参数: 传给初始化函数的位置参数，按顺序展开。

        Raises:
            ValueError: 最大线程数量小于 1。
            TypeError: 指定的初始化函数不可调用。
        """
        super().__init__(
            max_workers=最大线程数量,
            thread_name_prefix=线程名称前缀,
            initializer=线程初始化函数,
            initargs=tuple(初始化函数参数),
        )
        self.投递任务时阻塞 = 投递任务时阻塞
        self.最大线程数量 = 最大线程数量
        self._限额 = _任务限额(最大线程数量)

    @property
    def 已投递任务数量(self) -> int:
        """返回阻塞模式下尚未完成的单个投递任务数。"""
        return self._限额.数量

    def 投递任务(self, *任务函数: Any, **传入参数: Any) -> Future:
        """依次传入函数、位置参数和关键字参数，返回可读取结果或异常的 Future。

        Args:
            任务函数: 第一个位置参数是要执行的函数，后面依次是传给该函数的位置参数。
            传入参数: 以关键字形式传给任务函数的参数。

        Returns:
            调用 `result()` 等待结果。任务执行失败时，该方法会重新抛出异常。

        Raises:
            RuntimeError: 线程池已经关闭或无法接收新任务。

        Examples:
            from pyefun.并发 import 线程池

            with 线程池(最大线程数量=2) as 池:
                任务 = 池.投递任务(round, 3.14159, ndigits=2)
                assert 任务.result() == 3.14
        """
        if not self.投递任务时阻塞:
            return self.submit(*任务函数, **传入参数)
        self._限额.占用()
        try:
            任务 = self.submit(*任务函数, **传入参数)
        except BaseException:
            self._限额.归还()
            raise
        任务.add_done_callback(lambda _: self._限额.归还())
        return 任务

    def 设置任务结束回调函数(self, future: Future, 回调函数: Callable[[Any], Any]) -> None:
        """任务成功时将其返回值传给回调，取消或异常时请使用 future.result() 检查。

        Args:
            future: 由 `投递任务` 返回的任务对象。
            回调函数: 接收一个参数，即任务成功时的返回值。任务已成功完成时会立即调用。
        """

        def 完成(任务: Future) -> None:
            if not 任务.cancelled() and 任务.exception() is None:
                回调函数(任务.result())

        future.add_done_callback(完成)

    def shutdown(self, wait: bool = True, *, cancel_futures: bool = False) -> None:
        """唤醒等待名额的提交者，并按 ThreadPoolExecutor 的约定关闭线程池。

        Args:
            wait: 设为 True 会等待正在执行及仍需执行的任务完成后再返回。
            cancel_futures: 设为 True 会取消尚未开始的任务。正在执行的任务继续运行。
        """
        self._限额.关闭()
        super().shutdown(wait, cancel_futures=cancel_futures)

    def 等待(self) -> None:
        """停止接收任务并等待所有已投递任务结束。"""
        self.shutdown()

    def 批量投递任务(
        self,
        任务函数: Callable[..., Any],
        *任务参数数组: Iterable,
        超时: float | None = None,
        chunksize: int = 1,
    ) -> Iterator:
        """按输入顺序迭代结果。超时为总秒数，批量投递直接使用 map，不受单个投递限额限制。

        Args:
            任务函数: 对每组输入执行一次的可调用对象。
            任务参数数组: 每个可迭代对象提供一列位置参数。多列按位置配对，到最短的一列为止。
            超时: 从批量投递开始计算的总秒数。None 表示不限时。
            chunksize: 兼容标准库 map 的参数。在线程池中更改它不影响分组。

        Returns:
            按原顺序产生任务结果的迭代器。任务执行异常会在读取对应结果时抛出。

        Raises:
            TimeoutError: 在规定的总时间内未取得下一项结果。

        Examples:
            from pyefun.并发 import 线程池

            with 线程池(最大线程数量=2) as 池:
                结果 = 池.批量投递任务(pow, [2, 3, 4], [3, 2, 1])
                assert list(结果) == [8, 9, 4]
        """
        return self.map(任务函数, *任务参数数组, timeout=超时, chunksize=chunksize)
