"""文本转码、摘要和进制转换。

带异常处理装饰器的兼容接口在转换失败时返回 False。自动检测编码时才需要 chardet。
"""

import base64
import binascii
import hashlib
import hmac
from typing import Literal
from urllib import parse

from .公用函数 import 异常处理返回类型逻辑型


def 编码_检查(bytes: bytes) -> str:
    """用 chardet 推测编码名称，无法识别时返回 unknown。

    Args:
        bytes: 要检查的原始字节。

    Raises:
        ModuleNotFoundError: 尚未安装 pyefun[text] 中的 chardet。
    """
    try:
        import chardet
    except ModuleNotFoundError as exc:
        if exc.name != "chardet":
            raise
        raise ModuleNotFoundError("自动检测编码需要 chardet，请安装 pyefun[text]") from exc
    return chardet.detect(bytes)["encoding"] or "unknown"


def 文本编码转换(内容: str | bytes, 来源编码: str, 目标编码: str) -> bytes:
    """转换编码并保留原始换行符。

    Args:
        内容: 文本或待解码的字节串。
        来源编码: 字节串的编码。空串表示自动检测，传入文本时忽略。
        目标编码: 输出所用的编码，如 utf-8 或 gbk。

    Returns:
        转码后的字节。自动检测无法识别时，返回原字节串。

    Raises:
        LookupError: 指定的编码名称不存在。
        UnicodeEncodeError: 目标编码无法表示某个字符。
    """
    if isinstance(内容, str):
        return 内容.encode(目标编码)
    if not 来源编码:
        来源编码 = 编码_检查(内容)
        if 来源编码 == "unknown" or 来源编码 == 目标编码:
            return 内容
    return 内容.decode(来源编码, errors="replace").encode(目标编码)


@异常处理返回类型逻辑型
def 编码_UTF8编码(内容: str) -> bytes | Literal[False]:
    """将文本编码为 UTF-8 字节。"""
    return 内容.encode("utf-8")


@异常处理返回类型逻辑型
def 编码_UTF8解码(内容: bytes) -> str | Literal[False]:
    """解码 UTF-8 字节，遇到无效序列时返回 False。"""
    return 内容.decode("utf-8")


@异常处理返回类型逻辑型
def 编码_URL编码(内容: str | bytes) -> str | Literal[False]:
    """对 URL 路径进行百分号编码，保留正斜杠。"""
    return parse.quote(内容)


@异常处理返回类型逻辑型
def 编码_URL解码(内容: str | bytes) -> str | Literal[False]:
    """解码 URL 中的百分号转义，保留加号。"""
    return parse.unquote(内容)


@异常处理返回类型逻辑型
def 编码_GBK编码(内容: str) -> bytes | Literal[False]:
    """将文本编码为 GBK 字节，无法表示时返回 False。"""
    return 内容.encode("gbk")


@异常处理返回类型逻辑型
def 编码_GBK解码(内容: bytes) -> str | Literal[False]:
    """解码 GBK 字节，遇到无效序列时返回 False。"""
    return 内容.decode("gbk")


@异常处理返回类型逻辑型
def 编码_ANSI到USC2(内容: str) -> str | Literal[False]:
    """以 ascii() 输出带引号的转义文本，沿用旧版 USC2 名称。"""
    return ascii(内容)


@异常处理返回类型逻辑型
def 编码_USC2到ANSI(内容: str) -> str | Literal[False]:
    """还原 Python 转义序列，保留原有引号与未转义的中文。"""
    # 没有转义起点时，重新编码再解码只会还原原文。
    if type(内容) is str and "\\" not in 内容:
        return 内容
    return 内容.encode("ascii", errors="backslashreplace").decode("unicode_escape")


@异常处理返回类型逻辑型
def 编码_BASE64编码(内容: str | bytes) -> str | Literal[False]:
    """返回 Base64 文本，字符串输入先用 UTF-8 编码。"""
    数据 = 内容.encode("utf-8") if isinstance(内容, str) else 内容
    return base64.b64encode(数据).decode("ascii")


@异常处理返回类型逻辑型
def 编码_BASE64解码(内容: str | bytes, 返回字节集: bool = False) -> str | bytes | Literal[False]:
    """解码 Base64 内容。

    Args:
        内容: Base64 格式的文本或字节。
        返回字节集: 图片等二进制数据请设为 True。

    Returns:
        默认返回 UTF-8 文本，指定返回字节集时返回原始字节，解码失败返回 False。
    """
    数据 = base64.b64decode(内容)
    return 数据 if 返回字节集 else 数据.decode("utf-8")


@异常处理返回类型逻辑型
def 加密_MD5(内容: str, 编码: str = "utf-8") -> str | Literal[False]:
    """返回文本的十六进制 MD5 摘要，仅用于兼容旧数据。"""
    return hashlib.md5(内容.encode(编码)).hexdigest()


@异常处理返回类型逻辑型
def 加密_SHA(内容: object, 方式: int = 0) -> str | Literal[False]:
    """计算 str(内容) 的 UTF-8 字节摘要。

    Args:
        内容: 待转换为字符串的对象。
        方式: 0 至 4 依次表示 SHA-1、SHA-224、SHA-256、SHA-384、SHA-512。

    Returns:
        小写十六进制摘要，方式无效时返回 False。
    """
    算法 = {
        0: hashlib.sha1,
        1: hashlib.sha224,
        2: hashlib.sha256,
        3: hashlib.sha384,
        4: hashlib.sha512,
    }
    return 算法[方式](str(内容).encode("utf-8")).hexdigest()


@异常处理返回类型逻辑型
def 加密_SHA3(内容: object, 方式: int = 0) -> str | Literal[False]:
    """计算 str(内容) 的 UTF-8 字节摘要。

    Args:
        内容: 待转换为字符串的对象。
        方式: 0 至 3 依次表示 SHA3-224、SHA3-256、SHA3-384、SHA3-512。

    Returns:
        小写十六进制摘要，方式无效时返回 False。
    """
    算法 = {0: hashlib.sha3_224, 1: hashlib.sha3_256, 2: hashlib.sha3_384, 3: hashlib.sha3_512}
    return 算法[方式](str(内容).encode("utf-8")).hexdigest()


@异常处理返回类型逻辑型
def 加密_HmacSHA256(key: str, 内容: str) -> str | Literal[False]:
    """使用 UTF-8 密钥和文本计算 HMAC-SHA256，返回 Base64 文本。"""
    摘要 = hmac.digest(key.encode("utf-8"), 内容.encode("utf-8"), "sha256")
    return base64.b64encode(摘要).decode("ascii")


@异常处理返回类型逻辑型
def 加密_CRC32(内容: str) -> int | Literal[False]:
    """返回 UTF-8 字节的 CRC32 整数校验值。"""
    return binascii.crc32(内容.encode("utf-8"))


@异常处理返回类型逻辑型
def 进制_十到二(十进制数: int) -> str | Literal[False]:
    """返回带 0b 前缀的二进制文本。"""
    return bin(十进制数)


@异常处理返回类型逻辑型
def 进制_十到八(十进制数: int) -> str | Literal[False]:
    """返回带 0o 前缀的八进制文本。"""
    return oct(十进制数)


@异常处理返回类型逻辑型
def 进制_十到十六(十进制长整数: int) -> str | Literal[False]:
    """返回带 0x 前缀的小写十六进制文本。"""
    return hex(十进制长整数)


@异常处理返回类型逻辑型
def 进制_二到十(二进制文本: str) -> int | Literal[False]:
    """解析二进制整数，允许省略 0b 前缀。"""
    return int(二进制文本, base=2)


@异常处理返回类型逻辑型
def 进制_八到十(八进制文本: str) -> int | Literal[False]:
    """解析八进制整数，允许省略 0o 前缀。"""
    return int(八进制文本, base=8)


@异常处理返回类型逻辑型
def 进制_十六到十(十六进制文本: str) -> int | Literal[False]:
    """解析十六进制整数，允许省略 0x 前缀。"""
    return int(十六进制文本, base=16)
