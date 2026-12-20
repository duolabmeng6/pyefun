"""对象存储共用的参数和内容检查。错误信息不回显凭据或签名地址。"""

from urllib.parse import urlsplit


def _检查配置(访问密钥ID: str, 访问密钥: str, 存储桶: str) -> None:
    for 名称, 值 in (("访问密钥ID", 访问密钥ID), ("访问密钥", 访问密钥), ("存储桶", 存储桶)):
        if not isinstance(值, str) or not 值.strip():
            raise ValueError(f"{名称}不能为空")


def _服务地址(地址: str) -> str:
    if not isinstance(地址, str) or not 地址 or any(字符.isspace() for 字符 in 地址):
        raise ValueError("请提供有效的服务地址")
    if "://" not in 地址:
        地址 = "https://" + 地址
    部分 = urlsplit(地址)
    if (
        部分.scheme not in ("http", "https")
        or not 部分.hostname
        or 部分.username is not None
        or 部分.query
        or 部分.fragment
        or "\\" in 地址
    ):
        raise ValueError("服务地址须为不带凭据、查询参数和片段的 HTTP 或 HTTPS 地址")
    return 地址.rstrip("/")


def _检查长度(数据: bytes, 长度: int | None) -> bytes:
    if 长度 is not None and len(数据) != 长度:
        raise OSError("下载的字节数与对象长度不符")
    return 数据
