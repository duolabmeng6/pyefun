"""协程池测试。分别演示直接投递和限制投递数量，成功结果由回调收集。"""

import asyncio
from threading import Lock

from pyefun.模块.协程池 import 协程池


async def 任务函数(参数1: int, 参数2: str, 参数3: str) -> str:
    """模拟短任务，返回编号及参数。"""
    await asyncio.sleep(0.01)
    return f"{参数1} {参数2} {参数3}"


def 演示(阻塞: bool) -> None:
    """投递 9 个任务，所有任务结束后检查返回值。"""
    任务数量 = 9
    池 = 协程池(3, 投递任务时阻塞=阻塞)
    任务列表 = []
    结果 = []
    输出锁 = Lock()

    def 任务完成(返回结果: str) -> None:
        # 回调可能来自不同线程，把结果和对应的进度一起输出。
        with 输出锁:
            结果.append(返回结果)
            print("任务完成", 返回结果)
            if 阻塞:
                print(f"进度 {len(结果) / 任务数量:.2%}")

    try:
        for 编号 in range(任务数量):
            任务 = 池.投递任务(任务函数, 参数1=编号, 参数2="b", 参数3="c")
            池.设置任务结束回调函数(任务, 任务完成)
            任务列表.append(任务)
    finally:
        池.等待()
    for 任务 in 任务列表:
        任务.result()
    print("完成数量", len(结果))


def 模式1_全部任务一次性投递() -> None:
    演示(阻塞=False)


def 模式2_任务完成后投递() -> None:
    演示(阻塞=True)


if __name__ == "__main__":
    模式1_全部任务一次性投递()
    模式2_任务完成后投递()
