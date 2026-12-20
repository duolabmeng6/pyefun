"""通过 PyEfun 现有的 OSS 客户端操作一个存储桶。使用时需要选装 `pyefun[cloud]`。"""

from collections.abc import Iterator
from contextlib import closing
from typing import BinaryIO
from xml.etree import ElementTree

from ._对象存储 import _服务地址, _检查配置
from ._磁盘 import _分块写入, _分块大小, _磁盘


def _检查响应(状态: int, 允许: tuple[int, ...] = (200,)) -> None:
    if 状态 not in 允许:
        raise OSError(f"OSS 操作失败，状态码 {状态}")


def _确认复制(内容: bytes, 标记: str | None) -> None:
    """完整读取复制回执。即使 HTTP 成功也不能把错误正文当作复制完成。"""
    if not 内容 and 标记:
        return
    try:
        结果 = ElementTree.fromstring(内容)
    except ElementTree.ParseError as 错误:
        raise OSError("OSS 复制回执不完整") from 错误
    if 结果.tag.rsplit("}", 1)[-1] != "CopyObjectResult" or not 结果.findtext("{*}ETag"):
        raise OSError("OSS 未确认复制完成")


class OSS文件存储(_磁盘):
    """使用阿里云 OSS。复用现有授权和存储桶接口，调用文件操作时才会发送请求。"""

    def __init__(
        self,
        访问密钥ID: str,
        访问密钥: str,
        端点: str,
        存储桶: str,
        路径前缀: str = "",
        *,
        只读: bool = False,
    ) -> None:
        """连接一个已存在的 OSS 桶。凭据由调用方提供，请勿写入源码。

        Args:
            访问密钥ID: 阿里云 AccessKey ID。
            访问密钥: 与 ID 配对的 AccessKey Secret。
            端点: 桶所在地域的 OSS 服务地址，省略协议时使用 HTTPS。
            存储桶: 已创建的 Bucket 名称。
            路径前缀: 限定操作范围的目录，例如 `项目甲` 或 `项目甲/`。列举结果会去掉此前缀。
            只读: 是否禁止使用此实例写入、复制、移动和删除。

        Raises:
            ModuleNotFoundError: 未安装 cloud 组的 oss2。
            ValueError: 缺少凭据、存储桶、服务地址或指定了不安全的前缀。
        """
        super().__init__(只读, 路径前缀)
        _检查配置(访问密钥ID, 访问密钥, 存储桶)
        端点 = _服务地址(端点)
        from ..阿里云SDK import _加载SDK

        self._sdk = _加载SDK("oss2")
        from ..阿里云SDK.oss import 初始化Bucket, 获取授权

        self.auth = 获取授权(访问密钥ID, 访问密钥)
        self.bucket = 初始化Bucket(self.auth, 端点, 存储桶)

    def _写入(self, 键: str, 数据: bytes | BinaryIO) -> bool:
        _检查响应(self.bucket.上传文件(键, 数据).status)
        return True

    def _读取(self, 键: str, 输出: BinaryIO) -> None:
        with closing(self.bucket.获取文件(键)) as 对象:
            _检查响应(对象.status)
            _分块写入(iter(lambda: 对象.read(_分块大小), b""), 输出, 对象.content_length)

    def _临时链接(self, 路径: str, 有效秒数: int) -> str:
        return self.bucket.sign_url("GET", self._键(路径), 有效秒数, slash_safe=True)

    def _删除(self, 键: str) -> bool:
        _检查响应(self.bucket.删除文件(键).status, (200, 204))
        return True

    def _复制(self, 原键: str, 新键: str) -> bool:
        结果 = self.bucket.copy_object(self.bucket.bucket_name, 原键, 新键)
        _检查响应(结果.status)
        _确认复制(结果.resp.read(), 结果.etag)
        return True

    def _信息(self, 键: str) -> tuple[int, str | None]:
        try:
            对象 = self.bucket.head_object(键)
        except self._sdk.exceptions.NoSuchBucket:
            raise
        except self._sdk.exceptions.NotFound as 错误:
            raise FileNotFoundError(键) from 错误
        _检查响应(对象.status)
        if 对象.content_length is None:
            raise OSError("OSS 未返回文件长度")
        return 对象.content_length, 对象.content_type

    def _列举(self, 前缀: str) -> Iterator[str]:
        for 对象 in self._sdk.ObjectIterator(self.bucket, prefix=前缀):
            yield 对象.key


class OSSFileStorage(OSS文件存储):
    """保留 efcFile 的 OSS 构造参数。"""

    def __init__(
        self,
        access_key: str,
        secret_key: str,
        endpoint: str,
        bucket_name: str,
        path_prefix: str = "",
        *,
        read_only: bool = False,
    ) -> None:
        """创建 OSS 存储盘。

        Args:
            access_key: 访问密钥 ID。
            secret_key: 访问密钥。
            endpoint: OSS 服务端点。
            bucket_name: 存储桶名称。
            path_prefix: 桶内的目录前缀。
            read_only: 是否只允许读操作。
        """
        super().__init__(access_key, secret_key, endpoint, bucket_name, path_prefix, 只读=read_only)
