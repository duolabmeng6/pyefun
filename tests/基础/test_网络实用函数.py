"""以本地套接字和模拟响应验证网络工具。"""

import socket
from types import SimpleNamespace
from unittest.mock import MagicMock

from pyefun.核心易函数支持库 import 网络实用函数 as 网络


def test_查询服务降级和无效地址(monkeypatch):
    内容 = iter(
        [
            '{"cip":"无效"}',
            '{"ip": "192.0.2.1"}',
            "",
            "",
            'callback({"addr":"2001:db8::1"})',
            "",
            "",
            "",
        ]
    )

    def 响应(*args, **kwargs):
        正文 = next(内容)
        return SimpleNamespace(状态码=200 if 正文 else 503, 文本=正文)

    monkeypatch.setattr(网络.eRequests, "get", 响应)
    assert 网络.网页_取外网IP() == "192.0.2.1"
    assert 网络.网页_取外网IP() == "2001:db8::1"
    assert 网络.网页_取外网IP() == ""


def test_本机地址(monkeypatch):
    套接字 = MagicMock()
    套接字.return_value.__enter__.return_value.getsockname.return_value = ("192.0.2.2", 0)
    monkeypatch.setattr(socket, "socket", 套接字)
    assert 网络.取本机ip地址() == "192.0.2.2"
    套接字.return_value.__exit__.assert_called_once()


def test_本地端口():
    with socket.socket() as 本地:
        本地.bind(("127.0.0.1", 0))
        地址, 端口 = 本地.getsockname()
        assert not 网络.检测端口是否被占用(地址, 端口)
        本地.listen()
        assert 网络.检测端口是否被占用(地址, 端口)
