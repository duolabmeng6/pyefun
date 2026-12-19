"""向专用事件循环投递原生协程，收到结果后执行回调。"""

import asyncio

from pyefun import 时间统计
from pyefun.模块.协程池 import 协程池


async def 任务函数(i: int) -> int:
    await asyncio.sleep(0.02)
    return i


def 回调结果(接收参数: int) -> None:
    print("返回值", 接收参数)


def 工作任务() -> None:
    池 = 协程池(协程数量=10, 线程池数量=10, 投递任务时阻塞=False)
    任务列表 = []
    try:
        for 编号 in range(20):
            任务 = 池.投递任务(任务函数, 编号)
            池.设置任务结束回调函数(任务, 回调结果)
            任务列表.append(任务)
    finally:
        池.等待()
    for 任务 in 任务列表:
        任务.result()


if __name__ == "__main__":
    with 时间统计("协程总耗时"):
        工作任务()
