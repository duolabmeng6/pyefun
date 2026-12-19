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
    """用给定位置参数启动线程。启动失败返回 False，子线程内部异常由 threading 处理。

    跟随主线程结束为 True 时创建守护线程。解释器退出时守护线程可能来不及清理资源。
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
        """设置初始名额，负数引发 ValueError。"""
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
        """启动并登记线程，启动失败时返回 False。"""
        对象 = 启动线程(函数名, 参数, 跟随主线程结束)
        if 对象 is not False:
            self.__线程列表.append(对象)
        return 对象

    @异常处理返回类型逻辑型
    def 等待线程结束(self, 最长等待时间: float = 0) -> bool:
        """逐个等待线程。每个线程最多等待给定秒数，非正数表示不限时。

        全部结束返回 True，超时后仍有活动线程则返回 False。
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
        """判断指定线程是否已启动且尚未结束。"""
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
        """创建工作池，每个工作线程启动时调用一次可选的初始化函数。"""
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
        """依次传入函数、位置参数和关键字参数，返回可读取结果或异常的 Future。"""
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
        """任务成功时将其返回值传给回调，取消或异常时请使用 future.result() 检查。"""

        def 完成(任务: Future) -> None:
            if not 任务.cancelled() and 任务.exception() is None:
                回调函数(任务.result())

        future.add_done_callback(完成)

    def shutdown(self, wait: bool = True, *, cancel_futures: bool = False) -> None:
        """唤醒等待名额的提交者，并按 ThreadPoolExecutor 的约定关闭线程池。"""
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
        """按输入顺序迭代结果。超时为总秒数，批量投递直接使用 map，不受单个投递限额限制。"""
        return self.map(任务函数, *任务参数数组, timeout=超时, chunksize=chunksize)
