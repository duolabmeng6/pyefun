"""通过 boto3 访问 Amazon S3 和使用相同接口的存储服务。需要选装 `pyefun[s3]`。"""

from collections.abc import Iterator
from contextlib import closing
from typing import Any, BinaryIO

from ._对象存储 import _服务地址, _检查配置
from ._磁盘 import _分块写入, _分块大小, _推测类型, _磁盘


def _确认响应(响应: dict[str, Any], 状态: int = 200) -> None:
    if "Error" in 响应 or 响应.get("ResponseMetadata", {}).get("HTTPStatusCode", 状态) != 状态:
        raise OSError("S3 未确认操作完成")


class S3文件存储(_磁盘):
    """将 S3 的一个桶或桶内目录用作存储盘。复制和移动使用桶内的服务端复制。"""

    def __init__(
        self,
        访问密钥ID: str,
        访问密钥: str,
        端点: str | None,
        存储桶: str,
        路径前缀: str = "",
        *,
        区域: str = "auto",
        路径模式: bool = False,
        会话令牌: str | None = None,
        只读: bool = False,
    ) -> None:
        """创建 S3 客户端，不主动列举或创建存储桶。

        Args:
            访问密钥ID: Access Key ID。
            访问密钥: Secret Access Key。
            端点: S3 兼容服务的地址，省略协议时使用 HTTPS。传 None 时由 SDK 选择 AWS 端点。
            存储桶: 已有的桶名称。
            路径前缀: 桶内的目录，例如 `备份/`，列举结果会去掉该目录。
            区域: 签名使用的区域。R2 可用 auto，AWS 请指定桶所在区域。
            路径模式: 用路径传递桶名，适用于要求这种寻址方式的服务。默认由 SDK 选择。
            会话令牌: 临时凭据配套的 Session Token，长期凭据省略。
            只读: 是否禁止通过此实例写入、复制、移动和删除。

        Raises:
            ValueError: 缺少凭据、桶名、区域，或指定了无效的服务地址或前缀。
            ModuleNotFoundError: 未安装 s3 扩展。
        """
        super().__init__(只读, 路径前缀)
        _检查配置(访问密钥ID, 访问密钥, 存储桶)
        if 端点 is not None:
            端点 = _服务地址(端点)
        if not 区域 or (端点 is None and 区域 == "auto"):
            raise ValueError("请指定桶所在的区域")
        try:
            import boto3
        except ModuleNotFoundError as 错误:
            if 错误.name != "boto3":
                raise
            raise ModuleNotFoundError("S3 存储需要安装 pyefun[s3]", name="boto3") from 错误
        from botocore.config import Config
        from botocore.exceptions import ClientError

        self._服务错误 = ClientError
        self.bucket_name = 存储桶
        self.s3_client = boto3.client(
            "s3",
            aws_access_key_id=访问密钥ID,
            aws_secret_access_key=访问密钥,
            aws_session_token=会话令牌,
            endpoint_url=端点,
            region_name=区域,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path" if 路径模式 else "auto"},
            ),
        )

    def _写入(self, 键: str, 数据: bytes | BinaryIO) -> bool:
        结果 = self.s3_client.put_object(
            Bucket=self.bucket_name, Key=键, Body=数据, ContentType=_推测类型(键)
        )
        _确认响应(结果)
        return True

    def _读取(self, 键: str, 输出: BinaryIO) -> None:
        结果 = self.s3_client.get_object(Bucket=self.bucket_name, Key=键)
        with closing(结果["Body"]) as 文件:
            _确认响应(结果)
            _分块写入(iter(lambda: 文件.read(_分块大小), b""), 输出, 结果.get("ContentLength"))

    def _临时链接(self, 路径: str, 有效秒数: int) -> str:
        return self.s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket_name, "Key": self._键(路径)},
            ExpiresIn=有效秒数,
        )

    def _删除(self, 键: str) -> bool:
        结果 = self.s3_client.delete_object(Bucket=self.bucket_name, Key=键)
        _确认响应(结果, 204)
        return True

    def _复制(self, 原键: str, 新键: str) -> bool:
        结果 = self.s3_client.copy_object(
            Bucket=self.bucket_name, Key=新键, CopySource={"Bucket": self.bucket_name, "Key": 原键}
        )
        _确认响应(结果)
        if not 结果.get("CopyObjectResult", {}).get("ETag"):
            raise OSError("S3 未返回复制完成的 ETag")
        return True

    def _信息(self, 键: str) -> tuple[int, str | None]:
        try:
            结果 = self.s3_client.head_object(Bucket=self.bucket_name, Key=键)
        except self._服务错误 as 错误:
            if 错误.response.get("Error", {}).get("Code") in {"404", "NoSuchKey", "NotFound"}:
                raise FileNotFoundError(键) from 错误
            raise
        _确认响应(结果)
        return 结果["ContentLength"], 结果.get("ContentType")

    def _列举(self, 前缀: str) -> Iterator[str]:
        分页 = self.s3_client.get_paginator("list_objects_v2")
        for 页 in 分页.paginate(Bucket=self.bucket_name, Prefix=前缀):
            _确认响应(页)
            for 对象 in 页.get("Contents", []):
                yield 对象["Key"]


class S3FileStorage(S3文件存储):
    """保留 efcFile 的 S3 参数名称和顺序。"""

    def __init__(
        self,
        access_key: str,
        secret_key: str,
        endpoint_url: str | None,
        region_name: str = "auto",
        bucket_name: str = "",
        path_prefix: str = "",
        *,
        read_only: bool = False,
        use_path_style: bool = False,
        session_token: str | None = None,
    ) -> None:
        """创建 S3 存储盘。

        Args:
            access_key: 访问密钥 ID。
            secret_key: 访问密钥。
            endpoint_url: 服务端点。使用 AWS 默认端点时传 None，并填写区域。
            region_name: 签名区域。
            bucket_name: 已创建的存储桶名称，调用时须传入。
            path_prefix: 桶内的目录前缀。
            read_only: 是否只允许读操作。
            use_path_style: 是否在路径中传递桶名。
            session_token: 临时凭据的会话令牌。
        """
        super().__init__(
            access_key,
            secret_key,
            endpoint_url,
            bucket_name,
            path_prefix,
            区域=region_name,
            路径模式=use_path_style,
            会话令牌=session_token,
            只读=read_only,
        )
