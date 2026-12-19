"""通过 `pyefun[tools]` 中的 APScheduler 3.x 设置任务。每次调用新建并启动一个调度器，默认阻塞当前线程。"""

from collections.abc import Callable
from datetime import datetime
from typing import Any


def _启动(后台: bool, 并发: int, **任务: Any) -> None:
    """每次调用创建独立的调度器，未指定并发时使用库默认值。"""
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.schedulers.blocking import BlockingScheduler

    调度器类 = BackgroundScheduler if 后台 else BlockingScheduler
    调度器 = 调度器类(job_defaults={"max_instances": 并发} if 并发 else {})
    调度器.add_job(**任务)
    调度器.start()


def 时钟_循环间隔模式(
    后台模式: bool = False,
    子程序: Callable | None = None,
    元组参数: tuple | None = None,
    字典参数: dict | None = None,
    序号: str | None = None,
    weeks周: float = 0,
    days天: float = 0,
    hours小时: float = 0,
    minutes分钟: float = 0,
    seconds秒钟: float = 0,
    开始时间: str | datetime = "2020-01-01 00:00:01",
    结束时间: str | datetime | None = None,
    延时执行: int | None = None,
    同时允许的线程数: int = 0,
) -> None:
    """按多个时间单位之和循环执行。延时执行指定随机延迟的秒数上限。

    Args:
        后台模式: 为 True 时在后台调度，主进程必须保持运行。为 False 时调用会阻塞。
        子程序: 到期时调用的函数。实际使用时需提供可调用对象。
        元组参数: 传给子程序的位置参数。只有一个参数时也要写成单元素元组，如 `(3,)`。
        字典参数: 传给子程序的关键字参数，键应与参数名一致。
        序号: 任务在本次调度器中的字符串标识，省略时自动生成。
        weeks周: 每次间隔中的周数。
        days天: 额外间隔的天数，可与周数相加。
        hours小时: 额外间隔的小时数，可与天数相加。
        minutes分钟: 额外间隔的分钟数，可与小时数相加。
        seconds秒钟: 额外间隔的秒数。所有间隔分量均为零时，APScheduler 3.x 按一秒处理。
        开始时间: 计算间隔的起点，可用日期时间或时间文本。起点已过时从下一次到期开始执行。
        结束时间: 调度截止时间，省略时不限制结束时间。
        延时执行: 每次触发前额外等待的随机秒数上限，省略时不增加随机延迟。
        同时允许的线程数: 同一任务允许同时执行的实例数。0 沿用调度器默认值，通常为 1。

    Raises:
        TypeError: 未提供可用的子程序，或并发限制不是正整数且不为 0。
        ValueError: 时间格式无效或子程序无法接受给定参数。
    """
    _启动(
        后台模式,
        同时允许的线程数,
        func=子程序,
        trigger="interval",
        args=元组参数,
        kwargs=字典参数,
        id=序号,
        weeks=weeks周,
        days=days天,
        hours=hours小时,
        minutes=minutes分钟,
        seconds=seconds秒钟,
        start_date=开始时间,
        end_date=结束时间,
        jitter=延时执行,
    )


def 时钟_一次性运行(
    后台模式: bool = False,
    子程序: Callable | None = None,
    元组参数: tuple | None = None,
    字典参数: dict | None = None,
    序号: str | None = None,
    datetime运行的日期: datetime | str | None = None,
    同时允许的线程数: int = 0,
) -> None:
    """在指定日期运行一次，省略日期时尽快执行。后台模式需要宿主程序持续运行。默认阻塞模式下，任务执行完毕也不会自动关闭调度器。

    Args:
        后台模式: 为 True 时在后台调度，主进程必须保持运行。为 False 时调用会阻塞。
        子程序: 到期时调用的函数。实际使用时需提供可调用对象。
        元组参数: 传给子程序的位置参数。只有一个参数时也要写成单元素元组，如 `(3,)`。
        字典参数: 传给子程序的关键字参数，键应与参数名一致。
        序号: 任务在本次调度器中的字符串标识，省略时自动生成。
        datetime运行的日期: 触发任务的时间，可用 datetime 或可解析的日期时间文本。省略时尽快执行。
        同时允许的线程数: 同一任务允许同时执行的实例数。0 沿用调度器默认值，通常为 1。

    Raises:
        TypeError: 未提供可用的子程序。
        ValueError: 时间格式无效或子程序无法接受给定参数。
    """
    _启动(
        后台模式,
        同时允许的线程数,
        func=子程序,
        trigger="date",
        args=元组参数,
        kwargs=字典参数,
        id=序号,
        run_date=datetime运行的日期,
    )
