"""替换 HTTP 传输和底层执行器，检查真实包装器的状态、回调及资源归还。"""

from concurrent.futures import Future
from unittest.mock import Mock, patch

import pytest
import requests
from hypothesis import example, given
from hypothesis import strategies as st

import pyefun as ef
from pyefun.核心易函数支持库.线程操作 import _任务限额


@given(
    st.sampled_from(["get", "post", "head", "delete", "options"]),
    st.integers(100, 599) | st.sampled_from([0, 200, 201, 301, 302]),
    st.binary(max_size=50),
    st.booleans(),
    st.booleans(),
)
@example("post", 201, b"", True, True)
@example("head", 0, b"", False, False)
def test_方法与附加头仅作用一次且异常保留旧状态(方法, 状态, 数据, 跟随, 直连):
    地址 = "https://example.invalid/"
    头 = {"X-Test": "全局"}
    with ef.eRequests(全局头信息=头) as 客户端:
        头.clear()
        客户端.设置全局HTTP代理("http://example.invalid")
        原响应 = requests.Response()
        原响应.status_code = 状态
        原响应._content = 数据
        with patch.object(客户端.req, "request", return_value=原响应) as 请求:
            if not 状态:
                请求.side_effect = requests.Timeout()
            结果 = getattr(客户端, 方法)(
                地址, 附加头信息={"x-test": "单次"}, 允许重定向=跟随, 不使用代理访问=直连
            )
            assert 请求.call_args.args == (方法.upper(), 地址)
            参数 = 请求.call_args.kwargs
            assert 客户端.req.verify and "verify" not in 参数
            assert 参数["headers"]["X-Test"] == "单次"
            assert 参数["allow_redirects"] is 跟随
            assert 参数["proxies"]["https"] == ("" if 直连 else "http://example.invalid")
            assert 结果.状态码 == 状态
            assert 结果.访问失败 is (状态 not in {200, 301, 302})
            assert 结果.内容 == 结果.字节集 == (数据 if 状态 else b"")
            客户端.get(地址)
            assert 请求.call_args.kwargs["headers"]["x-test"] == "全局"
            assert "content-type" not in 请求.call_args.kwargs["headers"]
    客户端.关闭()
    with pytest.raises(RuntimeError):
        客户端.get(地址)


@given(st.integers(1, 12), st.lists(st.sampled_from(["占用", "归还", "关闭"]), max_size=60))
@example(1, ["占用", "关闭", "归还", "关闭", "占用"])
def test_限额在所有合法操作前缀下守恒(容量, 操作):
    限额 = _任务限额(容量)
    余量, 关闭 = 容量, False
    for 事件 in 操作:
        if 事件 == "关闭":
            限额.关闭()
            关闭 = True
        elif 事件 == "占用":
            if 关闭:
                with pytest.raises(RuntimeError):
                    限额.占用()
            elif 余量:  # 跳过将阻塞当前线程的调用
                限额.占用()
                余量 -= 1
        elif 余量 < 容量:
            限额.归还()
            余量 += 1
        assert 限额.数量 + 余量 == 容量
        assert 0 <= 限额.数量 <= 容量


@given(st.lists(st.sampled_from(["取消", "出错", "拒收", "成功"]), min_size=1, max_size=15))
def test_线程投递失败或未来对象完成时归还一次(操作):
    with ef.线程池(1) as 池, patch.object(池, "submit") as 提交:
        for 事件 in 操作:
            提交.side_effect = RuntimeError if 事件 == "拒收" else None
            提交.return_value = Future()
            if 事件 == "拒收":
                with pytest.raises(RuntimeError):
                    池.投递任务(int)
            else:
                结果 = 池.投递任务(int)
                assert 池.已投递任务数量 == 1
                回调 = Mock()
                池.设置任务结束回调函数(结果, 回调)
                if 事件 == "取消":
                    结果.cancel()
                elif 事件 == "出错":
                    结果.set_exception(ValueError())
                else:
                    结果.set_result(123)
                assert 回调.call_count == int(事件 == "成功")
            assert 池.已投递任务数量 == 0


@given(
    st.booleans(),
    st.lists(st.sampled_from(["出错", "拒收", "回调出错", "成功"]), min_size=1, max_size=12),
)
@example(True, ["回调出错", "成功"])
def test_进程投递成功失败和拒收都不泄漏名额(阻塞, 操作):
    with patch("multiprocessing.Pool") as 创建, patch("logging.Logger.exception") as 日志:
        池 = ef.进程池(1, 阻塞)
        提交 = 创建.return_value.apply_async
        for 事件 in 操作:
            提交.side_effect = RuntimeError if 事件 == "拒收" else None
            if 事件 == "拒收":
                with pytest.raises(RuntimeError):
                    池.投递任务(int)
            else:
                成功, 失败 = Mock(side_effect=ValueError if 事件 == "回调出错" else None), Mock()
                池.投递任务(int, 成功, 失败, 42)
                assert 池.已投递任务数量 == int(阻塞)
                if 事件 == "出错":
                    错误 = ValueError()
                    提交.call_args.kwargs["error_callback"](错误)
                    失败.assert_called_once_with(错误)
                    成功.assert_not_called()
                else:
                    提交.call_args.kwargs["callback"](42)
                    成功.assert_called_once_with(42)
                    失败.assert_not_called()
            assert 池.已投递任务数量 == 0
        assert 日志.call_count == 操作.count("回调出错")
        池.等待()


@given(st.lists(st.booleans(), max_size=10), st.integers(1, 1000))
@example([True, False], 1)
def test_等待限时返回实际存活状态(存活, 毫秒):
    组 = ef.线程()
    对象组 = []
    with patch("pyefun.核心易函数支持库.线程操作.启动线程") as 启动:
        for 活跃 in 存活:
            启动.return_value = Mock()
            启动.return_value.is_alive.return_value = 活跃
            对象组.append(组.启动线程(int))
    assert 组.等待线程结束(毫秒 / 1000) is (not any(存活))
    assert 组.取运行的线程数() == sum(存活)
    for 对象 in 对象组:
        对象.join.assert_called_once_with(毫秒 / 1000)
        对象.is_alive.return_value = False
    assert 组.等待线程结束()


@given(st.ip_addresses(), st.integers(0, 3))
def test_外网地址忽略错误响应且首次有效即停止(地址, 成功位置):
    响应 = [
        Mock(状态码=500, 文本=""),
        Mock(状态码=200, 文本='{"ip":"bad"}'),
        Mock(状态码=200, 文本=""),
    ]
    if 成功位置 < 3:
        键 = ["cip", "ip", "addr"][成功位置]
        响应[成功位置] = Mock(状态码=200, 文本=f'{{"{键}":"{地址}"}}')
    with patch.object(ef.eRequests, "get", side_effect=响应) as 取:
        assert ef.网页_取外网IP() == (str(地址) if 成功位置 < 3 else "")
        assert 取.call_count == min(成功位置 + 1, 3)
        assert all(c.kwargs["超时"] == 5 for c in 取.call_args_list)


@given(st.ip_addresses(v=4), st.integers(1, 65535), st.booleans())
def test_端口与主机信息在连接后释放(地址, 端口, 能连接):
    主机 = str(地址)
    assert ef.网址_取域名(f"https://{主机}:{端口}/目录") == f"{主机}:{端口}"
    with patch("socket.create_connection") as 连接:
        if not 能连接:
            连接.side_effect = TimeoutError
        assert ef.检测端口是否被占用(主机, 端口) is 能连接
        连接.assert_called_once_with((主机, 端口), timeout=3)
        if 能连接:
            连接.return_value.__exit__.assert_called_once()
    with patch("socket.socket") as 套接字:
        实例 = 套接字.return_value.__enter__.return_value
        实例.getsockname.return_value = (主机, 端口)
        assert ef.取本机ip地址() == 主机
        实例.send.assert_not_called()
        套接字.return_value.__exit__.assert_called_once()


@given(st.lists(st.integers(), max_size=6), st.booleans())
def test_线程句柄和调用线程相互独立(参数, 守护):
    当前 = ef.线程_取当前线程()
    assert 当前.ident == ef.线程_取线程标识符()
    assert 当前.name == ef.取当前线程名称()
    assert 当前 in ef.线程_取所有活动对象()
    assert ef.线程_取主线程() in ef.线程_取所有活动对象()
    assert ef.线程_取活动对象数() >= 1
    with patch("threading.Thread") as 创建:
        assert ef.启动线程(tuple, iter(参数), 守护) is 创建.return_value
        创建.assert_called_once_with(target=tuple, args=tuple(参数), daemon=守护)
        创建.return_value.start.assert_called_once_with()
