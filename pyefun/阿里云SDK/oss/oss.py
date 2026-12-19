"""对象存储客户端。保留 oss2 原生接口，调用中文方法时透传服务异常。"""

from collections.abc import Callable, Mapping
from itertools import islice
from typing import Any

from .. import _加载SDK

oss2 = _加载SDK("oss2")

__all__ = ["获取授权", "初始化Bucket"]

_请求头 = Mapping[str, str] | None
_查询参数 = Mapping[str, Any] | None
_进度回调 = Callable[[int, int | None], None] | None
_字节范围 = tuple[int | None, int | None] | None


class 获取授权(oss2.Auth):
    """使用旧版 oss2.Auth 签名方式，调用方自行提供访问凭据。"""

    def __init__(self, access_key_id: str, access_key_secret: str) -> None:
        """创建授权对象，不读取本地配置。"""
        super().__init__(access_key_id, access_key_secret)


class 初始化Bucket(oss2.Bucket):
    """对单个 OSS 存储桶执行操作。上传和下载方法均返回 SDK 响应。"""

    def __init__(
        self,
        auth: Any,
        endpoint: str,
        bucket_name: str,
        is_cname: bool = False,
        session: Any = None,
        connect_timeout: float | None = None,
        app_name: str = "",
        enable_crc: bool = True,
    ) -> None:
        """用授权对象、服务端点和存储桶名称初始化客户端，连接超时以秒为单位。"""
        super().__init__(
            auth,
            endpoint,
            bucket_name,
            is_cname=is_cname,
            session=session,
            connect_timeout=connect_timeout,
            app_name=app_name,
            enable_crc=enable_crc,
        )

    def 上传文件(
        self, key: str, data: Any, headers: _请求头 = None, progress_callback: _进度回调 = None
    ) -> Any:
        """将数据上传到指定对象键，同名对象可能被覆盖。回调参数为已传字节和总字节。"""
        return self.put_object(key, data, headers=headers, progress_callback=progress_callback)

    def 获取文件(
        self,
        key: str,
        byte_range: _字节范围 = None,
        headers: _请求头 = None,
        progress_callback: _进度回调 = None,
        process: str | None = None,
        params: _查询参数 = None,
    ) -> Any:
        """返回可读取的对象响应，byte_range 的起止字节位置均包含在内。"""
        return self.get_object(
            key,
            byte_range=byte_range,
            headers=headers,
            progress_callback=progress_callback,
            process=process,
            params=params,
        )

    def 删除文件(self, key: str, params: _查询参数 = None, headers: _请求头 = None) -> Any:
        """按对象键和查询参数调用删除操作，保留版本参数及请求头。"""
        return self.delete_object(key, params=params, headers=headers)

    def 上传文件从文件路径(
        self, key: str, filename: str, headers: _请求头 = None, progress_callback: _进度回调 = None
    ) -> Any:
        """上传指定本地文件到对象键，同名对象可能被覆盖。"""
        return self.put_object_from_file(
            key, filename, headers=headers, progress_callback=progress_callback
        )

    def 下载文件(
        self,
        key: str,
        filename: str,
        byte_range: _字节范围 = None,
        headers: _请求头 = None,
        progress_callback: _进度回调 = None,
        process: str | None = None,
        params: _查询参数 = None,
    ) -> Any:
        """将对象下载到本地文件，已有文件可能被覆盖。可按闭区间选取字节范围。"""
        return self.get_object_to_file(
            key,
            filename,
            byte_range=byte_range,
            headers=headers,
            progress_callback=progress_callback,
            process=process,
            params=params,
        )

    def 列举文件(
        self,
        前缀: str = "",
        delimiter: str = "",
        marker: str = "",
        max_keys: int = 100,
        max_retries: int | None = None,
        headers: _请求头 = None,
    ) -> list[str]:
        """按 SDK 迭代顺序返回对象键，最多返回 max_keys 个。

        Args:
            前缀: 只列举以该字符串开头的对象。
            delimiter: 按分隔符归组，默认不归组。
            marker: 从这个键之后开始列举。
            max_keys: 总返回数量上限，为零时不发起请求。
            max_retries: SDK 请求失败时的重试次数。
            headers: 附加请求头。

        Returns:
            对象键或分组前缀列表，最多取指定数量，单页最多请求 1000 项。

        Raises:
            ValueError: max_keys 为负数。
        """
        if max_keys < 0:
            raise ValueError("max_keys 不能为负数")
        if max_keys == 0:
            return []
        迭代器 = oss2.ObjectIterator(
            self,
            prefix=前缀,
            delimiter=delimiter,
            marker=marker,
            max_keys=min(max_keys, 1000),
            max_retries=max_retries,
            headers=headers,
        )
        return [对象.key for 对象 in islice(迭代器, max_keys)]
