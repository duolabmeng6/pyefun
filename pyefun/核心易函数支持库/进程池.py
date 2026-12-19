"""进程与进程池。在可导入的模块顶层定义任务，在主程序入口内启动进程。"""

from __future__ import annotations

import logging
import multiprocessing
from collections.abc import Callable, Iterable
from multiprocessing.pool import AsyncResult
from typing import Any

from .线程操作 import _任务限额


class 进程队列:
    """跨进程传递可序列化对象的队列。"""

    def __init__(self) -> None:
        """创建一个空队列。"""
        self.队列对象 = multiprocessing.Queue()

    def 加入数据(self, 要加入的数据: Any) -> None:
        """将对象送入队列，接收方得到反序列化的副本。

        Args:
            要加入的数据: 可由 pickle 序列化的对象。入队后避免再修改它，后台线程可能仍在序列化。
        """
        self.队列对象.put(要加入的数据)

    def 获取数据(self, 超时: float | None = None) -> Any:
        """从队列中取出一项并返回反序列化后的对象。

        Args:
            超时: 最多等待的秒数。None 表示等到有数据，0 表示立即尝试。

        Raises:
            Empty: 指定时间内没有可读取的对象，使用 `queue.Empty` 捕获。
        """
        return self.队列对象.get(timeout=超时)

    def 关闭(self) -> None:
        """停止使用队列，等待本进程已经加入的数据写入管道。"""
        self.队列对象.close()
        self.队列对象.join_thread()


class 进程:
    """封装一个 multiprocessing.Process 及其生命周期。"""

    def __init__(
        self,
        子程序名: Callable[..., Any],
        元组参数: tuple = (),
        字典参数: dict | None = None,
        进程名: str | None = None,
    ) -> None:
        """创建尚未启动的子进程，传入目标函数、位置参数、关键字参数和可选名称。

        Args:
            子程序名: 子进程执行的函数。建议在可导入模块的顶层定义。
            元组参数: 传给目标函数的位置参数。单个参数写成 `(值,)`。
            字典参数: 传给目标函数的关键字参数。省略时使用空字典。
            进程名: 便于区分任务的名称，省略时由 multiprocessing 生成。
        """
        self.进程对象 = multiprocessing.Process(
            target=子程序名, args=元组参数, kwargs=字典参数 or {}, name=进程名
        )

    def 启动(self) -> None:
        """启动子进程。每个实例只能启动一次。"""
        self.进程对象.start()

    def 关闭(self) -> None:
        """释放句柄，进程仍在运行时引发 ValueError。"""
        self.进程对象.close()

    def 等待进程(self, 超时时间: float | None = None) -> None:
        """等待已启动的进程退出，超时不会终止进程。

        Args:
            超时时间: 等待上限，单位为秒。None 表示一直等待。

        Returns:
            进程结束或超时均返回 None。用 `是否存在()` 区分两者。
        """
        self.进程对象.join(超时时间)

    def 取进程名(self) -> str:
        """返回进程名称。"""
        return self.进程对象.name

    def 是否存在(self) -> bool:
        """判断进程是否已启动且尚未退出。"""
        return self.进程对象.is_alive()

    def 取pid(self) -> int | None:
        """返回子进程的 PID，尚未启动时返回 None。"""
        return self.进程对象.pid

    def 取退出码(self) -> int | None:
        """返回退出码。进程尚未退出时返回 None，正常完成通常为 0。"""
        return self.进程对象.exitcode

    def 终止子进程(self) -> int | None:
        """历史名称，只读取退出码，不发送终止信号。推荐使用取退出码。"""
        return self.取退出码()

    def 守护(self, 是否守护进程: bool = True) -> None:
        """在启动前设置守护属性。父进程退出时会尝试终止守护子进程。

        Args:
            是否守护进程: 设为 True 时，父进程退出会尝试终止此子进程。守护进程不能再创建子进程。
        """
        self.进程对象.daemon = 是否守护进程


class 进程池:
    """通过 multiprocessing.Pool 执行任务，需要在用完后调用等待释放资源。"""

    def __init__(self, 进程数: int, 投递任务时阻塞: bool = True) -> None:
        """创建工作进程。请在主程序的入口保护内初始化进程池。

        Args:
            进程数: 同时用于执行任务的工作进程数，至少为 1。
            投递任务时阻塞: 设为 True 时，未完成的单个任务达到进程数后，继续投递会等待空位。

        Raises:
            ValueError: 进程数小于 1。
        """
        self.进程池对象 = multiprocessing.Pool(processes=进程数)
        self.投递任务时阻塞 = 投递任务时阻塞
        self.最大线程数量 = 进程数
        self._限额 = _任务限额(进程数)

    @property
    def 已投递任务数量(self) -> int:
        """返回阻塞模式下单独投递且尚未完成的任务数。"""
        return self._限额.数量

    def 投递任务(
        self,
        子程序: Callable[..., Any],
        回调函数: Callable[[Any], Any] | None = None,
        回调报错: Callable[[BaseException], Any] | None = None,
        *args: Any,
        **kwds: Any,
    ) -> AsyncResult:
        """投递一个任务并返回 AsyncResult。args 和 kwds 传给子程序。

        成功时将结果交给回调函数，失败时将异常交给回调报错。
        回调在父进程的结果处理线程执行，应尽快返回，不要等待本池其他任务。

        Args:
            子程序: 在工作进程中运行的函数，建议定义在可导入模块的顶层。
            回调函数: 接收成功结果的函数。无需回调时传 None。
            回调报错: 接收任务异常的函数。无需错误回调时传 None。
            args: 传给子程序的位置参数，写在两个回调参数之后。
            kwds: 传给子程序的关键字参数。

        Returns:
            异步任务对象。用 `取返回值` 等待并取得结果，任务失败时将抛出其异常。
        """
        限额 = self._限额 if self.投递任务时阻塞 else None

        def 包装(回调: Callable | None) -> Callable:
            def 完成(结果: Any) -> None:
                if 限额:
                    限额.归还()
                if 回调 is not None:
                    try:
                        回调(结果)
                    except Exception:
                        # 未处理的回调异常会导致 multiprocessing 的结果处理线程退出。
                        logging.getLogger(__name__).exception("进程池回调失败")

            return 完成

        if 限额:
            限额.占用()
        try:
            return self.进程池对象.apply_async(
                子程序, args, kwds, callback=包装(回调函数), error_callback=包装(回调报错)
            )
        except BaseException:
            if 限额:
                限额.归还()
            raise

    def 投递任务2(self, 子程序: Callable[[Any], Any], 迭代列表: Iterable) -> AsyncResult:
        """批量投递，不受单个任务限额限制。取结果时按输入顺序返回列表或抛出异常。

        Args:
            子程序: 接收一个参数的函数，每个输入元素调用一次。
            迭代列表: 提供任务输入的可迭代对象，每个元素都应可序列化。

        Returns:
            异步任务对象。用 `取返回值` 取得按输入顺序排列的结果列表。
        """
        return self.进程池对象.map_async(子程序, 迭代列表)

    def 等待(self) -> None:
        """停止接收新任务，等待已有任务完成并回收进程。"""
        self.停止添加子进程()
        self.等待子进程结束()

    def 停止添加子进程(self) -> None:
        """停止接收新任务，已投递的任务继续执行。"""
        self._限额.关闭()
        self.进程池对象.close()

    def 终止所有子进程(self) -> None:
        """立即终止工作进程，可能丢弃未完成的任务。"""
        self._限额.关闭()
        self.进程池对象.terminate()

    def 等待子进程结束(self) -> None:
        """等待工作进程退出。须先停止接收任务或终止工作进程。"""
        self.进程池对象.join()

    def 取返回值(self, 启动对象: AsyncResult) -> Any:
        """等待并返回单个或批量任务的结果，任务异常时重新抛出。

        Args:
            启动对象: 由 `投递任务` 或 `投递任务2` 返回的异步任务对象。
        """
        return 启动对象.get()
