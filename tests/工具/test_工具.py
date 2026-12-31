"""工具模块离线行为，外部网络、桌面输入和消息发送均由替身隔离。"""

import asyncio
import logging
import queue
import sys
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
from threading import Barrier, Event
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from pyefun.模块 import 剪切板操作, 文件下载
from pyefun.模块.aria2文件下载 import Aria2Rpc
from pyefun.模块.javascript引擎 import javscript, 运行js
from pyefun.模块.动态导包 import 导入模块
from pyefun.模块.协程池 import 协程池
from pyefun.模块.数据类型 import 有序字典
from pyefun.模块.日志 import 创建日志类
from pyefun.模块.终端类 import 终端类
from pyefun.模块.自动化模块 import 自动化模块
from pyefun.模块.苹果系统操作 import 系统通知
from pyefun.模块.邮件2 import 发送QQ邮箱


@pytest.mark.parametrize("阻塞", [True, False])
def test_协程池提交(阻塞):
    async def 两倍(值):
        await asyncio.sleep(0)
        return 值 * 2

    池 = 协程池(1, 阻塞, 线程池数量=1)
    结果 = []
    try:
        任务 = 池.投递任务(两倍, 值=4)
        池.设置任务结束回调函数(任务, 结果.append)
        assert 池.投递任务(两倍, 2).result(timeout=3) == 4
        assert 池.投递任务2(sum, [1, 2]).result(timeout=3) == 3
        with pytest.raises(ZeroDivisionError):
            池.投递任务2(lambda: 1 / 0).result(timeout=3)
    finally:
        池.等待()
    assert 结果 == [8]
    assert 池.running == 0
    assert 池.task_progress(4) == 100
    assert not 池.get_task()
    with pytest.raises(RuntimeError):
        池.投递任务(两倍, 5)
    池.释放线程()


def test_协程池状态():
    with pytest.raises(ValueError):
        协程池(0)
    循环 = asyncio.new_event_loop()
    池 = 协程池(loop=循环)
    完成 = Event()
    try:
        任务 = 池.投递任务2(完成.wait, 3)
        assert 池.running == 池.已投递任务数量 == 1
        assert 池.task_progress(1) == 0
        完成.set()
        assert 任务.result(timeout=3)
    finally:
        池.stop_loop()
        assert not 循环.is_closed()
        循环.close()


def test_协程池并发登记不保留每次完成的标记():
    池 = 协程池()
    待办, 完成, 进度 = 池.task_create()
    assert 待办.empty() and 完成.empty() and 进度 == []

    def 一组任务(组号):
        for 编号 in range(1000):
            池.task_add((组号, 编号))
            池.task_done(None)

    try:
        with ThreadPoolExecutor(4) as 线程:
            list(线程.map(一组任务, range(8)))
        assert 池.running == 池.已投递任务数量 == 0
        assert 池.task_progress(10000) == 80
        with pytest.raises(queue.Empty):
            池.task_done(None)
        assert 池.task_progress(8001) == 99
        assert not any(isinstance(值, queue.Queue) and not 值.empty() for 值 in vars(池).values())
    finally:
        池.等待()


def test_协程池等待不能在登记途中关闭循环():
    开始登记, 继续登记, 开始等待 = Event(), Event(), Event()

    class 延迟登记池(协程池):
        def task_add(self, item=1):
            开始登记.set()
            assert 继续登记.wait(5)
            super().task_add(item)

    池 = 延迟登记池()

    def 结算():
        开始等待.set()
        池.等待()

    with ThreadPoolExecutor(2) as 线程:
        提交 = 线程.submit(池.投递任务, asyncio.sleep, 0, result="已入库")
        assert 开始登记.wait(5)
        关闭 = 线程.submit(结算)
        assert 开始等待.wait(5)
        try:
            with pytest.raises(TimeoutError):
                关闭.result(timeout=0.05)
        finally:
            继续登记.set()
        关闭.result(timeout=5)
        assert 提交.result().result(timeout=5) == "已入库"
    assert 池.running == 0 and 池.task_progress(1) == 100


def test_协程池日结与退出同时等待都能收到最后一笔():
    池 = 协程池()
    到齐, 放行 = Barrier(3, timeout=5), Event()
    账本 = []

    def 结算():
        到齐.wait()
        池.等待()
        return 账本.copy()

    def 最后一笔():
        assert 放行.wait(5)
        return 42

    with ThreadPoolExecutor(2) as 线程:
        try:
            池.设置任务结束回调函数(池.投递任务2(最后一笔), 账本.append)
            请求 = [线程.submit(结算) for _ in range(2)]
            到齐.wait()
            已结束, _ = wait(请求, timeout=0.05, return_when=FIRST_COMPLETED)
            assert not 已结束
        finally:
            放行.set()
            池.等待()
        assert [任务.result(timeout=5) for 任务 in 请求] == [[42], [42]]


def test_数据类型():
    值 = 有序字典(a=1, b=2)
    值.move_to_end("a")
    assert list(值) == ["b", "a"]


def test_动态导入(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(tmp_path)
    (tmp_path / "本地模块.py").write_text("数值 = 5", encoding="utf8")
    assert 导入模块("*.py")["数值"] == 5
    assert 导入模块("空目录/*.py") == {}


def test_日志隔离(tmp_path):
    原处理器 = logging.getLogger().handlers.copy()
    路径 = str(tmp_path / "日志.log")
    日志 = 创建日志类(路径)
    try:
        assert 创建日志类(路径) is 日志
        日志.info("你好")
        assert Path(路径).read_text(encoding="utf8").count("你好") == 1
        assert logging.getLogger().handlers == 原处理器
    finally:
        for 处理器 in 日志.handlers.copy():
            日志.removeHandler(处理器)
            处理器.close()


def test_终端():
    终端 = 终端类()
    with pytest.raises(RuntimeError):
        终端.取返回结果()
    终端.运行([sys.executable, "-c", "print(int(input())*2)"])
    终端.标准输入(b"30\n")
    终端.关闭标准输入()
    assert 终端.取返回结果().strip() == "60"


def test_下载器(tmp_path, monkeypatch):
    响应 = MagicMock()
    响应.headers = {}
    响应.iter_content.return_value = [b"12", b"", b"34"]
    下载 = MagicMock()
    下载.return_value.__enter__.return_value = 响应
    monkeypatch.setattr("requests.get", 下载)
    目标 = tmp_path / "下载"
    回调 = []
    assert 文件下载.下载文件("模拟", 目标, lambda *值: 回调.append(值))
    assert 目标.read_bytes() == b"1234"
    assert len(回调) == 2 and 回调[-1][0] == 0
    响应.headers = {"content-length": "4"}
    assert 文件下载.下载文件("模拟", 目标, lambda *值: 回调.append(值))
    assert 回调[-1][0] == 100 and 回调[-1][-1] == 0
    响应.raise_for_status.side_effect = ValueError
    with pytest.raises(ValueError):
        文件下载.下载文件("模拟", 目标)
    assert 目标.read_bytes() == b"1234"


def test_剪贴板模拟(monkeypatch):
    剪贴板 = Mock()
    剪贴板.copy.side_effect = lambda 内容: setattr(剪贴板.paste, "return_value", 内容)
    monkeypatch.setitem(sys.modules, "pyperclip", 剪贴板)
    剪切板操作.置剪辑板文本("易函数")
    assert 剪切板操作.取剪辑板文本() == "易函数"
    assert 剪切板操作.剪辑板中可有文本()
    剪切板操作.清除剪辑板()
    assert not 剪切板操作.剪辑板中可有文本()


def test_脚本引擎模拟(monkeypatch):
    引擎 = Mock()
    运行时 = 引擎.get.return_value
    运行时.name = "Node"
    上下文 = 运行时.compile.return_value
    上下文.eval.return_value = 上下文.call.return_value = 3
    monkeypatch.setitem(sys.modules, "execjs", 引擎)
    函数 = "function add(a,b){return a+b;}"
    js = javscript()
    js.加载代码(函数)
    assert js.取运行环境() == "Node"
    assert js.执行("add", 1, 2) == 3
    上下文.call.assert_called_once_with("add", 1, 2)
    assert js.运行("1+2") == 运行js(函数, "add(1,2)") == 3


def test_下载服务模拟():
    客户端 = Aria2Rpc(secret="example")
    客户端.server = Mock()
    方法 = getattr(客户端.server, "aria2.addUri")
    方法.return_value = "编号"
    assert 客户端.add_uri("测试") == "编号"
    方法.assert_called_once_with("token:example", ["测试"], None, None)
    客户端.destroy()
    assert 客户端.server is None


def test_邮件模拟(tmp_path, monkeypatch):
    模拟 = MagicMock()
    monkeypatch.setattr("smtplib.SMTP_SSL", 模拟)
    文件 = tmp_path / "附件.txt"
    文件.write_bytes(b"data")
    发送QQ邮箱("a@example.org", "b@example.org", "x", "标题", "正文", 附件文件=文件)
    服务 = 模拟.return_value.__enter__.return_value
    服务.login.assert_called_once_with("a@example.org", "x")
    邮件 = 服务.send_message.call_args.args[0]
    assert 邮件["Subject"] == "标题"
    assert next(邮件.iter_attachments()).get_payload(decode=True) == b"data"
    服务.set_debuglevel.assert_not_called()


def test_通知文本独立传入(monkeypatch):
    调用 = Mock(return_value=SimpleNamespace(stdout=""))
    monkeypatch.setattr("subprocess.run", 调用)
    系统通知("标题", '含有 "引号"')
    assert 调用.call_args.args[0][-2:] == ["标题", '含有 "引号"']


def test_桌面模拟(monkeypatch):
    桌面 = Mock()
    monkeypatch.setitem(sys.modules, "pyautogui", 桌面)
    自动 = 自动化模块()
    自动.鼠标右键按下(1, 2)
    桌面.mouseDown.assert_called_once_with(1, 2, button="right")
    桌面.pixelMatchesColor.return_value = True
    assert 自动.检查指定位置的像素值(1, 2)
    自动._ocr = Mock(return_value=([([[1, 2], [3, 2], [3, 4], [1, 4]], "标签", 0.99)], None))
    assert 自动.找字("标签", (10, 20, 80, 70)) == (12, 23)
    assert 自动.找字("其他") is False
