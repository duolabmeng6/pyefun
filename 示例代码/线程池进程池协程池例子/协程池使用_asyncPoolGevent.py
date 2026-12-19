"""在 gevent 线程池中测量各任务耗时，不修改进程的全局行为。"""

from time import sleep

from pyefun import 取现行时间, 时间统计
from pyefun.模块.协程池Gevent import 协程池


def 工作线程4(参数: int) -> None:
    with 时间统计() as 计时:
        sleep(0.02)
        print(取现行时间(), 参数, 计时.取耗时(), "毫秒")


if __name__ == "__main__":
    池 = 协程池(协程数量=9)
    try:
        任务列表 = [池.投递任务(工作线程4, 编号) for 编号 in range(11)]
        池.等待()
        for 任务 in 任务列表:
            任务.get()
    finally:
        池.关闭()
