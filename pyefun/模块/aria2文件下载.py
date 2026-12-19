"""通过 XML-RPC 调用用户指定的 aria2 服务。"""

from __future__ import annotations

import xmlrpc.client as xmlrpclib
from pathlib import Path
from typing import Any


class Aria2Rpc(object):
    """延迟创建服务连接，配置密钥时为请求附加令牌。"""

    def __init__(self, uri: str = "http://127.0.0.1:6800/rpc", secret: str | None = None) -> None:
        self.rpc_uri = uri
        self.rpc_secret = secret
        self.server = None

    def connect(self) -> xmlrpclib.ServerProxy:
        """创建或复用 XML-RPC 客户端。"""
        if self.server is None:
            self.server = xmlrpclib.ServerProxy(self.rpc_uri, allow_none=True)
        return self.server

    def destroy(self) -> None:
        """丢弃缓存的客户端。"""
        self.server = None

    def call(self, name: str, *args: Any) -> Any:
        """调用指定的远程方法，网络异常向上传播。"""
        if self.rpc_secret is not None:
            args = ("token:{}".format(self.rpc_secret),) + args
        return getattr(self.connect(), name)(*args)

    def ping(self) -> bool:
        """版本请求成功时返回 True。"""
        try:
            self.get_version()
            return True
        except Exception:
            return False

    def list_methods(self) -> list[str]:
        """返回服务支持的方法列表。"""
        return self.call("system.listMethods")

    def add_uri(
        self, uris: str | list[str] | None, options: dict | None = None, position: int | None = None
    ) -> str:
        """添加一个或多个下载地址，返回任务编号。"""
        uris = [uris] if isinstance(uris, str) else uris
        return self.call("aria2.addUri", uris, options, position)

    def add_torrent(
        self,
        torrent: str,
        uris: str | list[str] | None = None,
        options: dict | None = None,
        position: int | None = None,
    ) -> str:
        """从本地种子文件添加任务，返回任务编号。"""
        uris = [uris] if isinstance(uris, str) else uris
        torrent = xmlrpclib.Binary(Path(torrent).read_bytes())
        return self.call("aria2.addTorrent", torrent, uris, options, position)

    def add_meta_link(
        self, meta_link: str, options: dict | None = None, position: int | None = None
    ) -> list[str]:
        """读取 Metalink 文件，返回任务编号列表。"""
        meta_link = xmlrpclib.Binary(Path(meta_link).read_bytes())
        return self.call("aria2.addMetalink", meta_link, options, position)

    def remove(self, gid: str) -> str:
        """移除指定任务。"""
        return self.call("aria2.remove", gid)

    def pause(self, gid: str) -> str:
        """暂停指定任务。"""
        return self.call("aria2.pause", gid)

    def un_pause(self, gid: str) -> str:
        """继续指定任务。"""
        return self.call("aria2.unpause", gid)

    def tell_status(self, gid: str) -> dict:
        """返回任务当前状态。"""
        return self.call("aria2.tellStatus", gid)

    def tell_active(self, keys: list[str] | None = None) -> list[dict]:
        """列出活动任务，keys 可限制字段。"""
        return self.call("aria2.tellActive", keys)

    def tell_waiting(self, offset: int, num: int, keys: list[str] | None = None) -> list[dict]:
        """分页列出等待任务。"""
        return self.call("aria2.tellWaiting", offset, num, keys)

    def tell_stopped(self, offset: int, num: int, keys: list[str] | None = None) -> list[dict]:
        """分页列出停止任务。"""
        return self.call("aria2.tellStopped", offset, num, keys)

    def remove_result(self, gid: str) -> str:
        """移除指定任务的下载记录。"""
        return self.call("aria2.removeDownloadResult", gid)

    def purge_result(self, gid: str | None = None) -> str:
        """省略 gid 时清空下载记录。兼容旧调用，指定 gid 时仅移除该条记录。"""
        if gid is not None:
            return self.remove_result(gid)
        return self.call("aria2.purgeDownloadResult")

    def get_version(self) -> dict:
        """返回服务版本信息。"""
        return self.call("aria2.getVersion")

    def get_global_option(self) -> dict:
        """返回服务全局配置。"""
        return self.call("aria2.getGlobalOption")


def 发起下载(
    aria2服务器地址: str, 服务器密钥: str | None = None, URL: str = "", 文件名: str = ""
) -> None:
    """提交 URL 和输出文件名。地址为空时使用本机 6800 端口。"""
    if aria2服务器地址 == "":
        aria2服务器地址 = "http://127.0.0.1:6800/rpc"
    rpc = Aria2Rpc(uri=aria2服务器地址, secret=服务器密钥)
    rpc.add_uri(URL, options={"out": 文件名})
