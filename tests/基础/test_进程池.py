"""使用可序列化的标准库任务，覆盖进程通信、异常分发和回收。"""

import queue

import pytest

from pyefun.核心易函数支持库.进程池 import 进程, 进程池, 进程队列


def test_进程生命周期和跨进程队列():
    消息 = 进程队列()
    子进程 = 进程(消息.加入数据, 字典参数={"要加入的数据": "中文"}, 进程名="发送")
    子进程.守护()
    try:
        assert 子进程.取进程名() == "发送"
        assert 子进程.取pid() is None and 子进程.取退出码() is None
        子进程.启动()
        assert 子进程.取pid() > 0
        assert 消息.获取数据(超时=10) == "中文"
        子进程.等待进程(超时时间=10)
        assert not 子进程.是否存在()
        assert 子进程.取退出码() == 子进程.终止子进程() == 0
        with pytest.raises(queue.Empty):
            消息.获取数据(超时=0.01)
    finally:
        if 子进程.是否存在():
            子进程.进程对象.terminate()
            子进程.等待进程(超时时间=5)
        子进程.关闭()
        消息.关闭()


@pytest.mark.parametrize("阻塞", [True, False])
def test_进程池回调与异常(阻塞):
    池 = 进程池(1, 投递任务时阻塞=阻塞)
    结果 = []
    报错 = []
    try:
        任务 = 池.投递任务(pow, 结果.append, 报错.append, 2, exp=3)
        assert 任务.get(timeout=10) == 8
        assert 池.取返回值(任务) == 8
        失败 = 池.投递任务(int, 结果.append, 报错.append, "x")
        with pytest.raises(ValueError):
            失败.get(timeout=10)
        assert 结果 == [8] and len(报错) == 1 and isinstance(报错[0], ValueError)
        assert 池.已投递任务数量 == 0
        assert 池.投递任务2(abs, [-1, 0, 2]).get(timeout=10) == [1, 0, 2]
    finally:
        池.等待()
    with pytest.raises((RuntimeError, ValueError)):
        池.投递任务(abs, None, None, -1)


def test_回调异常不会中断结果处理(caplog):
    池 = 进程池(1)

    def 出错的回调(返回值):
        raise ValueError("回调异常")

    try:
        assert 池.投递任务(abs, 出错的回调, None, -1).get(timeout=10) == 1
        assert 池.投递任务(abs, None, None, -2).get(timeout=10) == 2
        assert "进程池回调失败" in caplog.text
    finally:
        池.等待()


def test_显式停止():
    池 = 进程池(1)
    池.终止所有子进程()
    池.等待子进程结束()


def test_队列传递副本():
    队列 = 进程队列()
    原数据 = {"内容": [1, 2]}
    try:
        队列.加入数据(原数据)
        结果 = 队列.获取数据(超时=3)
        assert 结果 == 原数据 and 结果 is not 原数据
    finally:
        队列.关闭()


def test_底层拒绝投递时归还名额():
    池 = 进程池(1)
    try:
        池.进程池对象.close()
        with pytest.raises(ValueError):
            池.投递任务(abs, None, None, -2)
        assert 池.已投递任务数量 == 0
    finally:
        池.等待()
