"""使用事件控制线程先后顺序，验证线程、锁和任务池。"""

import threading

import pytest

from pyefun.核心易函数支持库 import 线程操作 as 并发


def test_线程信息():
    主线程 = threading.main_thread()
    assert 并发.线程_取活动对象数() >= 1
    assert 并发.线程_取当前线程() is 主线程
    assert 并发.线程_取线程标识符() == 主线程.ident
    assert 主线程 in 并发.线程_取所有活动对象()
    assert 并发.线程_取主线程() is 主线程
    assert 并发.取当前线程名称() == 主线程.name


def test_线程启动与等待超时():
    事件 = threading.Event()
    管理 = 并发.线程()
    对象列表 = [管理.启动线程(事件.wait, 参数=[5], 跟随主线程结束=True) for _ in range(3)]
    try:
        assert 管理.取运行的线程数() == 3
        for 对象 in 对象列表:
            assert 对象.daemon and 管理.线程是否在运行(对象)
            assert 对象 in 管理.取运行中的线程对象()
        assert not 管理.等待线程结束(0.001)
    finally:
        事件.set()
    assert 管理.等待线程结束(3)
    assert 管理.取运行的线程数() == 0


def test_锁与信号量():
    for 锁 in (并发.互斥锁(), 并发.递归锁(), 并发.信号量()):
        assert 锁.进入() is None
        if isinstance(锁, 并发.递归锁):
            assert 锁.进入() is None
            assert 锁.退出() is None
        assert 锁.退出() is None
        assert 锁.退出() is False


def test_事件控制():
    事件 = 并发.事件锁()
    事件.通行()
    事件.堵塞()
    assert not 事件.lock.is_set()
    已完成 = threading.Event()

    def 任务():
        事件.等待()
        已完成.set()

    子线程 = 并发.启动线程(任务, 跟随主线程结束=True)
    try:
        assert not 已完成.is_set()
    finally:
        事件.通行()
        子线程.join(3)
    assert 已完成.is_set()


@pytest.mark.parametrize("阻塞", [False, True])
def test_单个投递初始化和批量操作(阻塞):
    初始化记录 = []
    回调结果 = []
    池 = 并发.线程池(1, 阻塞, "中文线程", 初始化记录.append, ["启动"])
    try:
        assert 池.投递任务(并发.取当前线程名称).result(timeout=3).startswith("中文线程")
        任务 = 池.投递任务(pow, 2, exp=3)
        池.设置任务结束回调函数(任务, 回调结果.append)
        assert 任务.result(timeout=3) == 8
        异常任务 = 池.投递任务(int, "x")
        池.设置任务结束回调函数(异常任务, 回调结果.append)
        with pytest.raises(ValueError):
            异常任务.result(timeout=3)
        assert 池.投递任务(abs, -5).result(timeout=3) == 5
        assert list(池.批量投递任务(pow, [2, 3], [2, 3], 超时=3)) == [4, 27]
    finally:
        池.等待()
    assert 初始化记录 == ["启动"]
    assert 回调结果 == [8]
    assert 池.已投递任务数量 == 0
    with pytest.raises(RuntimeError):
        池.投递任务(abs, 1)


def test_投递失败后归还名额():
    with 并发.线程池(1) as 池:
        with pytest.raises(TypeError):
            池.投递任务()
        assert 池.已投递任务数量 == 0
        assert 池.投递任务(abs, -1).result(timeout=3) == 1


def test_投递数量到上限时阻塞():
    允许结束 = threading.Event()
    开始投递 = threading.Event()
    第二个任务 = []
    with 并发.线程池(1) as 池:
        第一个任务 = 池.投递任务(允许结束.wait, 5)

        def 再次投递():
            开始投递.set()
            第二个任务.append(池.投递任务(abs, -5))

        投递线程 = 并发.启动线程(再次投递, 跟随主线程结束=True)
        try:
            assert 开始投递.wait(3)
            assert 池.已投递任务数量 == 1
            assert not 第二个任务
        finally:
            允许结束.set()
        assert 第一个任务.result(timeout=3)
        投递线程.join(3)
        assert 第二个任务[0].result(timeout=3) == 5
