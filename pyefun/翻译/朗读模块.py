"""按需初始化系统语音引擎。朗读依赖本机语音服务和 pyefun[translate]。"""

import multiprocessing
import sys
from collections.abc import Callable
from functools import wraps
from threading import Event, Thread
from typing import ParamSpec

_P = ParamSpec("_P")
_停止 = Event()
_监控: Thread | None = None


def threaded(fn: Callable[_P, None]) -> Callable[_P, Thread]:
    """把同步函数包装成启动新线程的函数。调用包装后的函数时返回线程对象。

    Args:
        fn: 要在线程中运行的同步函数，调用时传入的参数会原样转交。
    """

    @wraps(fn)
    def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> Thread:
        thread = Thread(target=fn, args=args, kwargs=kwargs)
        thread.start()
        return thread

    return wrapper


def speak(phrase: str) -> None:
    """同步朗读一句文本，完成或出错时释放引擎。

    Args:
        phrase: 交给本机 pyttsx3 引擎朗读的完整文本。
    """
    import pyttsx3

    engine = pyttsx3.init()
    try:
        engine.say(phrase)
        engine.runAndWait()
    finally:
        engine.stop()


def stop_speaker() -> None:
    """停止当前 Windows 朗读子进程，尚未朗读时无操作。"""
    if _监控 is not None and _监控.is_alive():
        _停止.set()
        _监控.join()


@threaded
def manage_process(p: multiprocessing.Process) -> None:
    """等待朗读进程结束或接收停止请求，随后回收进程。

    Args:
        p: 已经启动的朗读子进程，收到停止请求后会被终止。

    Returns:
        监控子进程的线程。调用线程的 `join()` 可等待监控结束。
    """
    while p.is_alive():
        if _停止.wait(0.05):
            p.terminate()
            break
    p.join()


def 朗读(phrase: str) -> None:
    """Windows 下异步朗读，macOS 使用系统语音，其他平台保持旧版空操作。

    Args:
        phrase: 交给系统语音服务的文本。Windows 会先停止正在播放的上一段。
    """
    global _监控
    if sys.platform == "win32":
        stop_speaker()
        _停止.clear()
        p = multiprocessing.Process(target=speak, args=(phrase,))
        p.start()
        _监控 = manage_process(p)
    elif sys.platform == "darwin":
        import subprocess

        subprocess.run(["say", "--", phrase], check=True)
