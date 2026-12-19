"""使用 APScheduler 3.x 设置任务，默认阻塞当前线程。"""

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
    """按多个时间单位之和循环执行。延时执行指定随机延迟的秒数上限。"""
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
    """在指定日期运行一次，省略日期时尽快执行。后台模式需要宿主程序持续运行。"""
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
