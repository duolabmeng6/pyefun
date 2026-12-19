"""本机网络信息及外网地址查询。"""

import ipaddress
import re
import socket

from .网络请求 import eRequests


def 网页_取外网IP() -> str:
    """依次访问第三方 IP 查询服务。返回 IP 地址，全部失败时返回空文本。

    服务方会收到当前出口 IP。离线环境可直接使用取本机ip地址。
    """
    服务列表 = (
        ("https://pv.sohu.com/cityjson", "cip"),
        ("https://ipservice.ws.126.net/locate/api/getLocByIp?callback=bowlder.cb._2", "ip"),
        ("https://api.bilibili.com/x/web-interface/zone?jsonp=jsonp", "addr"),
    )
    with eRequests() as 客户端:
        for 网址, 键名 in 服务列表:
            响应 = 客户端.get(网址, 超时=5)
            if 响应.状态码 != 200:
                continue
            匹配 = re.search(rf'"{键名}"\s*:\s*"([^"]+)"', 响应.文本)
            if 匹配:
                try:
                    return str(ipaddress.ip_address(匹配[1]))
                except ValueError:
                    continue
    return ""


def 取本机ip地址() -> str:
    """查询默认 IPv4 路由选择的本机地址。不发送数据，路由不可用时引发 OSError。"""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 80))
        return s.getsockname()[0]


def 检测端口是否被占用(ip: str, port: int) -> bool:
    """尝试连接指定的 TCP 服务，成功返回 True，连接失败或超时返回 False。

    Args:
        ip: 目标主机的 IP 地址或可解析的主机名。
        port: 要连接的 TCP 端口号。连接超时设为 3 秒。
    """
    try:
        with socket.create_connection((ip, port), timeout=3):
            return True
    except OSError:
        return False
