"""七牛对象存储。使用 `pyefun[qiniu]` 管理空间，通过绑定的域名下载私有对象。"""

from collections.abc import Iterator
from contextlib import nullcontext
from io import BytesIO
from typing import Any, BinaryIO
from urllib.parse import quote

from ._对象存储 import _服务地址, _检查配置
from ._磁盘 import _分块写入, _分块大小, _推测类型, _磁盘


def _检查结果(
    响应: tuple[dict[str, Any] | None, Any] | None, 键: str | None = None
) -> dict[str, Any] | None:
    # 复制和删除可以只返回成功状态，缺少整个回执则不能视为成功。
    if 响应 is None:
        raise OSError("七牛未返回操作回执")
    结果, 回执 = 响应
    if 键 is not None and 回执.status_code == 612:
        raise FileNotFoundError(键)
    if 回执.status_code != 200 or getattr(回执, "error", None) or (结果 and 结果.get("error")):
        raise OSError(f"七牛操作未成功，状态码 {回执.status_code}")
    return 结果


class 七牛文件存储(_磁盘):
    """使用七牛 Kodo 的一个空间或其中的目录。私有下载地址按每次请求生成。"""

    def __init__(
        self,
        访问密钥ID: str,
        访问密钥: str,
        存储桶: str,
        下载域名: str,
        路径前缀: str = "",
        *,
        只读: bool = False,
    ) -> None:
        """建立七牛客户端。凭据由应用传入，创建实例时不会上传文件。

        Args:
            访问密钥ID: 七牛 Access Key。
            访问密钥: 七牛 Secret Key。
            存储桶: 已创建的空间名称。
            下载域名: 空间绑定的下载域名，省略协议时使用 HTTPS。请勿附带签名、查询参数或文件名。
            路径前缀: 仅操作此目录下的文件。对外返回的路径不含此前缀。
            只读: 是否禁止通过此实例写入、复制、移动和删除。

        Raises:
            ValueError: 缺少凭据、空间名称，或域名和前缀无效。
            ModuleNotFoundError: 未安装 qiniu 扩展。
        """
        super().__init__(只读, 路径前缀)
        _检查配置(访问密钥ID, 访问密钥, 存储桶)
        self.domain = _服务地址(下载域名)
        try:
            import qiniu
        except ModuleNotFoundError as 错误:
            if 错误.name != "qiniu":
                raise
            raise ModuleNotFoundError("七牛存储需要安装 pyefun[qiniu]", name="qiniu") from 错误
        from qiniu.services.storage.uploaders import FormUploader

        self.bucket_name = 存储桶
        self.q = qiniu.Auth(访问密钥ID, 访问密钥)
        self.bucket = qiniu.BucketManager(self.q, preferred_scheme="https")
        self._上传器 = FormUploader(存储桶, auth=self.q, preferred_scheme="https")

    def _写入(self, 键: str, 数据: bytes | BinaryIO) -> bool:
        令牌 = self.q.upload_token(self.bucket_name, 键)
        # SDK 把空 bytes 当成没有传入内容。使用可定位的字节流也能上传零字节文件。
        with BytesIO(数据) if isinstance(数据, bytes) else nullcontext(数据) as 流:
            长度 = 流.seek(0, 2)
            流.seek(0)
            上传器 = self._上传器
            if 长度 > 8 * 1024**2:
                from qiniu.services.storage.uploaders import ResumeUploaderV2

                上传器 = ResumeUploaderV2(
                    self.bucket_name,
                    auth=self.q,
                    preferred_scheme="https",
                    regions=self._上传器.regions,
                )
            响应 = 上传器.upload(
                key=键, data=流, data_size=长度, mime_type=_推测类型(键), up_token=令牌
            )
        结果 = _检查结果(响应)
        if not 结果 or 结果.get("key") != 键:
            raise OSError("七牛未确认写入指定对象")
        return True

    def _签名下载(self, 键: str, 有效秒数: int) -> str:
        地址 = f"{self.domain}/{quote(键, safe='/')}"
        return self.q.private_download_url(地址, expires=有效秒数)

    def _临时链接(self, 路径: str, 有效秒数: int) -> str:
        return self._签名下载(self._键(路径), 有效秒数)

    def _读取(self, 键: str, 输出: BinaryIO) -> None:
        import requests

        长度, _ = self._信息(键)
        地址 = self._签名下载(键, 3600)
        try:
            with requests.get(地址, timeout=30, allow_redirects=False, stream=True) as 响应:
                if 响应.status_code != 200:
                    raise OSError(f"七牛下载失败，状态码 {响应.status_code}")
                _分块写入(响应.iter_content(chunk_size=_分块大小), 输出, 长度)
        except requests.RequestException:
            raise OSError("七牛下载请求失败，请检查下载域名和网络") from None

    def _删除(self, 键: str) -> bool:
        _检查结果(self.bucket.delete(self.bucket_name, 键))
        return True

    def _复制(self, 原键: str, 新键: str) -> bool:
        _检查结果(self.bucket.copy(self.bucket_name, 原键, self.bucket_name, 新键, force="true"))
        return True

    def _信息(self, 键: str) -> tuple[int, str | None]:
        结果 = _检查结果(self.bucket.stat(self.bucket_name, 键), 键)
        if not 结果 or "fsize" not in 结果:
            raise OSError("七牛未返回文件长度")
        return 结果["fsize"], 结果.get("mimeType")

    def _列举(self, 前缀: str) -> Iterator[str]:
        标记 = None
        已见 = set()
        while True:
            结果, 结束, 回执 = self.bucket.list(self.bucket_name, prefix=前缀, marker=标记)
            _检查结果((结果, 回执))
            if 结果 is None:
                raise OSError("七牛未返回文件列表")
            for 对象 in 结果.get("items", []):
                yield 对象["key"]
            if 结束 or not 结果:
                return
            标记 = 结果.get("marker")
            if not 标记 or 标记 in 已见:
                raise OSError("七牛返回的分页标记缺失或重复")
            已见.add(标记)


class QiniuFileStorage(七牛文件存储):
    """保留 efcFile 的七牛构造参数。"""

    def __init__(
        self,
        access_key: str,
        secret_key: str,
        bucket_name: str,
        domain: str,
        path_prefix: str = "",
        *,
        read_only: bool = False,
    ) -> None:
        """创建七牛存储盘。

        Args:
            access_key: 访问密钥 ID。
            secret_key: 访问密钥。
            bucket_name: 七牛空间名称。
            domain: 空间绑定的下载域名。
            path_prefix: 空间内的目录前缀。
            read_only: 是否只允许读操作。
        """
        super().__init__(access_key, secret_key, bucket_name, domain, path_prefix, 只读=read_only)
