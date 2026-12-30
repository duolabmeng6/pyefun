"""通过 XML-RPC 调用用户指定的 aria2 服务。

服务必须已启动并启用 RPC。添加任务后，文件保存在服务端。
"""

from __future__ import annotations

import xmlrpc.client as xmlrpclib
from pathlib import Path
from typing import Any


def _任务参数(选项: dict | None, 位置: int | None) -> tuple[dict | None, int | None]:
    # aria2 忽略 XML-RPC 的空值。传入位置时要用空字典占住选项这一位。
    if 选项 is None and 位置 is not None:
        选项 = {}
    return 选项, 位置


class Aria2Rpc(object):
    """延迟创建服务连接，配置密钥时为请求附加令牌。"""

    def __init__(self, uri: str = "http://127.0.0.1:6800/rpc", secret: str | None = None) -> None:
        """记录服务地址和认证配置，首次请求时再创建客户端。

        Args:
            uri: aria2 的 XML-RPC 地址，默认连接本机 6800 端口。
            secret: 服务端配置的 RPC 密钥。无需认证时传 None。
        """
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
        """调用指定的远程方法，网络异常向上传播。

        Args:
            name: 带命名空间的 RPC 方法名，例如 `aria2.getVersion`。
            args: 按远程接口顺序传入的位置参数。已配置的令牌会自动放在最前面。

        Returns:
            XML-RPC 客户端解析后的服务端响应。

        Raises:
            Fault: 服务端拒绝请求或远程方法执行出错。
        """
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
        """添加一个或多个下载地址，返回任务编号。

        Args:
            uris: 单个下载地址，或指向同一资源的地址列表。
            options: 传给 aria2 的任务选项，例如用 `dir` 指定服务端的保存目录。
            position: 任务插入等待队列的位置，从 0 开始计数。

        Returns:
            新任务的 GID，可交给 `tell_status` 查询进度。
        """
        uris = [uris] if isinstance(uris, str) else uris
        return self.call("aria2.addUri", uris, *_任务参数(options, position))

    def add_torrent(
        self,
        torrent: str,
        uris: str | list[str] | None = None,
        options: dict | None = None,
        position: int | None = None,
    ) -> str:
        """从本地种子文件添加任务，返回任务编号。

        Args:
            torrent: 客户端上的种子文件路径，文件内容会发送到服务端。
            uris: 可选的辅助下载地址，可传单个地址或地址列表。
            options: 传给 aria2 的任务选项，例如用 `dir` 指定服务端的保存目录。
            position: 任务插入等待队列的位置，从 0 开始计数。

        Raises:
            OSError: 客户端无法读取种子文件。
        """
        uris = [uris] if isinstance(uris, str) else uris
        if uris is None and (options is not None or position is not None):
            uris = []
        torrent = xmlrpclib.Binary(Path(torrent).read_bytes())
        return self.call("aria2.addTorrent", torrent, uris, *_任务参数(options, position))

    def add_meta_link(
        self, meta_link: str, options: dict | None = None, position: int | None = None
    ) -> list[str]:
        """读取 Metalink 文件，返回任务编号列表。

        Args:
            meta_link: 客户端上的 Metalink 文件路径，文件内容会发送到服务端。
            options: 传给 aria2 的任务选项，例如用 `dir` 指定服务端的保存目录。
            position: 任务插入等待队列的位置，从 0 开始计数。

        Raises:
            OSError: 客户端无法读取 Metalink 文件。
        """
        meta_link = xmlrpclib.Binary(Path(meta_link).read_bytes())
        return self.call("aria2.addMetalink", meta_link, *_任务参数(options, position))

    def remove(self, gid: str) -> str:
        """移除指定任务。

        Args:
            gid: 添加任务时返回的 GID 字符串。

        Returns:
            服务端返回的任务 GID。
        """
        return self.call("aria2.remove", gid)

    def pause(self, gid: str) -> str:
        """暂停指定任务。

        Args:
            gid: 添加任务时返回的 GID 字符串。

        Returns:
            服务端返回的任务 GID。
        """
        return self.call("aria2.pause", gid)

    def un_pause(self, gid: str) -> str:
        """继续指定任务。

        Args:
            gid: 添加任务时返回的 GID 字符串。

        Returns:
            服务端返回的任务 GID。
        """
        return self.call("aria2.unpause", gid)

    def tell_status(self, gid: str) -> dict:
        """返回任务当前状态。

        Args:
            gid: 添加任务时返回的 GID 字符串。

        Returns:
            任务信息字典，`status` 字段表示当前状态。
        """
        return self.call("aria2.tellStatus", gid)

    def tell_active(self, keys: list[str] | None = None) -> list[dict]:
        """列出活动任务，keys 可限制字段。

        Args:
            keys: 要保留的字段名列表，例如 `["gid", "status"]`。省略时不限定字段。
        """
        return self.call("aria2.tellActive", keys)

    def tell_waiting(self, offset: int, num: int, keys: list[str] | None = None) -> list[dict]:
        """分页列出等待任务。

        Args:
            offset: 起始位置，0 从首条开始，-1 从末条反向读取。
            num: 本次最多返回多少条记录。
            keys: 要保留的字段名列表，例如 `["gid", "status"]`。省略时不限定字段。
        """
        return self.call("aria2.tellWaiting", offset, num, keys)

    def tell_stopped(self, offset: int, num: int, keys: list[str] | None = None) -> list[dict]:
        """分页列出停止任务。

        Args:
            offset: 起始位置，0 从首条开始，-1 从末条反向读取。
            num: 本次最多返回多少条记录。
            keys: 要保留的字段名列表，例如 `["gid", "status"]`。省略时不限定字段。
        """
        return self.call("aria2.tellStopped", offset, num, keys)

    def remove_result(self, gid: str) -> str:
        """移除指定任务的下载记录。

        Args:
            gid: 要从结果列表删除的已停止任务的 GID。
        """
        return self.call("aria2.removeDownloadResult", gid)

    def purge_result(self, gid: str | None = None) -> str:
        """省略 gid 时清空下载记录。兼容旧调用，指定 gid 时仅移除该条记录。

        Args:
            gid: 只删除该 GID 对应的记录。传 None 会清空所有下载记录。
        """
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
    """提交 URL 和输出文件名。地址为空时使用本机 6800 端口。

    Args:
        aria2服务器地址: aria2 的 XML-RPC 地址。空串表示本机的默认服务。
        服务器密钥: 服务端配置的 RPC 密钥。无需认证时传 None。
        URL: 交给服务端下载的资源地址。
        文件名: 写入服务端下载目录的文件名。

    Returns:
        仅提交任务，不等待下载完成。需要任务编号时请用 `Aria2Rpc.add_uri`。
    """
    if aria2服务器地址 == "":
        aria2服务器地址 = "http://127.0.0.1:6800/rpc"
    rpc = Aria2Rpc(uri=aria2服务器地址, secret=服务器密钥)
    rpc.add_uri(URL, options={"out": 文件名})
