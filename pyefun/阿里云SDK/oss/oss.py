"""对象存储客户端。保留 oss2 原生接口，调用中文方法时透传服务异常。"""

from collections.abc import Callable, Mapping
from itertools import islice
from typing import Any

from pyefun.核心支持库._安全写入 import _安全覆盖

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
        """创建授权对象，不读取本地配置。

        Args:
            access_key_id: 阿里云访问密钥的 ID，需具备相应资源的操作权限。
            access_key_secret: 与该 ID 配对的访问密钥，请从安全配置读取。
        """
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
        """用授权对象、服务端点和存储桶名称初始化客户端，连接超时以秒为单位。

        Args:
            auth: 授权对象，可由 `获取授权` 创建。
            endpoint: 目标地域的 OSS 访问端点或绑定的自定义域名。
            bucket_name: 已创建的存储桶名称。
            is_cname: 使用已绑定到该桶的自定义域名时设为 `True`。
            session: 可复用的 oss2 请求会话，省略时由 SDK 创建。
            connect_timeout: 建立连接的超时秒数，省略时沿用 SDK 默认值。
            app_name: 加入请求 User-Agent 的应用标识。
            enable_crc: 是否让 SDK 执行 CRC 数据完整性校验。
        """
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
        """将数据上传到指定对象键，同名对象可能被覆盖。回调参数为已传字节和总字节。

        Args:
            key: 桶内的对象键，包含完整前缀，例如 `images/logo.png`。
            data: 直接上传的内容，可传字节串或可读的二进制流。传文件路径请用 `上传文件从文件路径`。
            headers: 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。
            progress_callback: 回调接收已传字节数和总字节数。总大小未知时第二个参数可能为 `None`。
        """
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
        """返回可读取的对象响应，byte_range 的起止字节位置均包含在内。

        Args:
            key: 桶内的对象键，包含完整前缀，例如 `images/logo.png`。
            byte_range: 从 0 开始的字节区间，两端均包含。`(0, 99)` 表示前 100 字节，省略时读取整个对象。
            headers: 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。
            progress_callback: 回调接收已传字节数和总字节数。总大小未知时第二个参数可能为 `None`。
            process: 交给 OSS 的处理指令，例如图片缩放参数。指定指令时，SDK 会修改传入的 `params` 字典。
            params: 附加查询参数，例如通过 `versionId` 指定对象版本。建议传入独立的字典。

        Raises:
            oss2.exceptions.NoSuchKey: 存储桶中没有指定的对象。
        """
        return self.get_object(
            key,
            byte_range=byte_range,
            headers=headers,
            progress_callback=progress_callback,
            process=process,
            params=params,
        )

    def 删除文件(self, key: str, params: _查询参数 = None, headers: _请求头 = None) -> Any:
        """按对象键和查询参数调用删除操作，保留版本参数及请求头。

        Args:
            key: 桶内的对象键，包含完整前缀，例如 `images/logo.png`。
            params: 附加查询参数，例如通过 `versionId` 指定对象版本。
            headers: 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。
        """
        return self.delete_object(key, params=params, headers=headers)

    def 上传文件从文件路径(
        self, key: str, filename: str, headers: _请求头 = None, progress_callback: _进度回调 = None
    ) -> Any:
        """上传指定本地文件到对象键，同名对象可能被覆盖。

        Args:
            key: 桶内的对象键，包含完整前缀，例如 `images/logo.png`。
            filename: 已有本地文件的路径，SDK 会读取其中的内容。
            headers: 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。
            progress_callback: 回调接收已传字节数和总字节数。总大小未知时第二个参数可能为 `None`。
        """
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
        """将对象下载到本地文件。下载成功后才替换同名文件，SDK 异常会传给调用方。

        Args:
            key: 桶内的对象键，包含完整前缀，例如 `images/logo.png`。
            filename: 本地保存路径，写入前请确认目录存在且允许覆盖。
            byte_range: 从 0 开始的字节区间，两端均包含。`(0, 99)` 表示前 100 字节，省略时读取整个对象。
            headers: 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。
            progress_callback: 回调接收已传字节数和总字节数。总大小未知时第二个参数可能为 `None`。
            process: 交给 OSS 的处理指令，例如图片缩放参数。指定指令时，SDK 会修改传入的 `params` 字典。
            params: 附加查询参数，例如通过 `versionId` 指定对象版本。建议传入独立的字典。

        Raises:
            oss2.exceptions.NoSuchKey: 存储桶中没有指定的对象。
        """
        with _安全覆盖(filename) as 暂存:
            return self.get_object_to_file(
                key,
                str(暂存),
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
