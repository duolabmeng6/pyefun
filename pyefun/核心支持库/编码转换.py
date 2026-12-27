"""文本转码、摘要和进制转换。

带异常处理装饰器的兼容接口在转换失败时返回 False。自动检测编码时才需要 chardet。
"""

import base64
import binascii
import codecs
import hashlib
import hmac
from typing import Literal
from urllib import parse

from .公用函数 import 异常处理返回类型逻辑型
from .文本操作 import _按表解码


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
        来源编码: 字节串的编码。空串表示调用 chardet 自动检测，传入文本时忽略。
        目标编码: 输出所用的编码，如 utf-8 或 gbk。

    Returns:
        转码后的字节。自动检测无法识别时返回原字节串。解码时无效的字节会被替换为 U+FFFD。

    Raises:
        ModuleNotFoundError: 传入字节并要求自动检测编码，但未安装 pyefun[text] 中的 chardet。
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
    """将文本编码为 UTF-8 字节。

    Args:
        内容: 待编码的 Unicode 文本，输出不额外添加字节顺序标记。
    """
    return 内容.encode("utf-8")


@异常处理返回类型逻辑型
def 编码_UTF8解码(内容: bytes) -> str | Literal[False]:
    """解码 UTF-8 字节，遇到无效序列时返回 False。

    Args:
        内容: 要按 UTF-8 严格解码的字节串。
    """
    return 内容.decode("utf-8")


# 每个字节的写法由标准库决定，沿用默认保留正斜杠的规则。
_URL字节表 = tuple(parse.quote_from_bytes(bytes([i])) for i in range(256))
_URL保留 = bytes(i for i, 写法 in enumerate(_URL字节表) if len(写法) == 1)


@异常处理返回类型逻辑型
def 编码_URL编码(内容: str | bytes) -> str | Literal[False]:
    """对 URL 路径进行百分号编码，保留正斜杠。

    Args:
        内容: 路径文本或原始字节。文本按 UTF-8 编码，空格会写成 %20。

    Examples:
        from pyefun.文本 import 编码_URL编码, 编码_URL解码

        路径 = "/产品/a b"
        转义 = 编码_URL编码(路径)
        assert 转义 == "/%E4%BA%A7%E5%93%81/a%20b"
        assert 编码_URL解码(转义) == 路径
    """
    if type(内容) is str:
        if 内容.isascii() and len(内容) <= 64:
            return 内容.translate(_URL字节表)
        数据 = 内容.encode("utf-8")
    elif type(内容) is bytes:
        数据 = 内容
    else:
        return parse.quote(内容)

    if len(数据) > 64:
        待转义 = 数据.translate(None, _URL保留)
        if not 待转义:
            return 数据.decode("ascii")
        if len(待转义) == len(数据):
            return "%" + 数据.hex("%").upper()
        # 只为少数几种字节批量替换。后面有新种类时，仍按完整的字节表编码。
        种类 = set(待转义[:64]) if len(数据) >= 1024 and len(待转义) * 5 <= len(数据) else None
        if 种类 and (len(种类) > 16 or 待转义.translate(None, bytes(种类))):
            种类 = None
        del 待转义
        if 种类:
            # 先处理原文里的 %，避免后面写出的 %XX 再次转义。
            if ord("%") in 种类:
                数据 = 数据.replace(b"%", b"%25")
                种类.remove(ord("%"))
            for 值 in 种类:
                数据 = 数据.replace(bytes([值]), _URL字节表[值].encode("ascii"))
            return 数据.decode("ascii")
    # 混排路径直接按字节查表输出原字符或 %XX，无须建立逐字节的字符串列表。
    return _按表解码(数据, "strict", _URL字节表)[0]


def _转义密集(路径: str | bytes) -> bool:
    # 在三分之一和三分之二处各取一段，减少长目录前缀和首尾转义对判断的影响。
    # 只据此选择算法，两种算法都会解码完整路径。
    左 = len(路径) // 3
    右 = 左 * 2
    if isinstance(路径, str):
        return 路径.count("%", 左, 左 + 128) >= 8 and 路径.count("%", 右, 右 + 128) >= 8
    return 路径.count(ord("%"), 左, 左 + 128) >= 8 and 路径.count(ord("%"), 右, 右 + 128) >= 8


def _批量解码(路径: str) -> bytes | None:
    # quoted-printable 的 =XX 和 %XX 都表示一个字节。排除原有的等号和软换行，
    # 再核对每个 %XX 都恰好缩短两字节，残缺转义交还原来的解码器。
    if "=" in 路径 or "\r" in 路径 or "\n" in 路径:
        return None
    原文 = binascii.a2b_qp(路径.replace("%", "="))
    if len(原文) != len(路径) - 2 * 路径.count("%"):
        return None
    return 原文


def _解码长路径(路径: str | bytes) -> bytes:
    if _转义密集(路径) and 路径.isascii():
        原文 = _批量解码(路径 if isinstance(路径, str) else 路径.decode("ascii"))
        if 原文 is not None:
            return 原文
    elif isinstance(路径, str):
        # 长文只有少量转义时，按字节替换更快。短文本直接交给 escape_decode。
        路径 = 路径.encode("ascii")
    路径 = 路径.replace("%", "\\x") if isinstance(路径, str) else 路径.replace(b"%", b"\\x")
    return codecs.escape_decode(路径)[0]


@异常处理返回类型逻辑型
def 编码_URL解码(内容: str | bytes) -> str | Literal[False]:
    """解码 URL 中的百分号转义，保留加号。

    Args:
        内容: 带百分号转义的文本或字节串。解码时按 UTF-8 处理，无法解码的字节会用替代字符表示。
    """
    if type(内容) is str:
        if "%" not in 内容:
            return 内容
        if not 内容.isascii() or "\\" in 内容:
            return parse.unquote(内容)
        数据 = 内容.replace("%", "\\x") if len(内容) < 1024 else None
    elif type(内容) is bytes and ord("\\") not in 内容:
        if ord("%") not in 内容:
            return 内容.decode("utf-8", "replace")
        数据 = 内容.replace(b"%", b"\\x") if len(内容) < 1024 else None
    else:
        return parse.unquote(内容)

    # 仅处理自己产生的十六进制转义，原文中的反斜杠不能被解释为控制字符。
    try:
        原始字节 = _解码长路径(内容) if 数据 is None else codecs.escape_decode(数据)[0]
    except ValueError:
        return parse.unquote(内容)  # 不完整或无效的百分号仍按原规则原样保留。
    return 原始字节.decode("utf-8", "replace")


@异常处理返回类型逻辑型
def 编码_GBK编码(内容: str) -> bytes | Literal[False]:
    """将文本编码为 GBK 字节，无法表示时返回 False。

    Args:
        内容: 需要写入 GBK 文件或传给旧系统的字符串。部分汉字和表情无法用 GBK 表示。
    """
    return 内容.encode("gbk")


@异常处理返回类型逻辑型
def 编码_GBK解码(内容: bytes) -> str | Literal[False]:
    """解码 GBK 字节，遇到无效序列时返回 False。

    Args:
        内容: 已知使用 GBK 编码的原始字节。该函数不会自动判断编码。
    """
    return 内容.decode("gbk")


@异常处理返回类型逻辑型
def 编码_ANSI到USC2(内容: str) -> str | Literal[False]:
    """以 ascii() 输出带引号的转义文本，沿用旧版 USC2 名称。

    Args:
        内容: 原始字符串。非 ASCII 字符会转换成反斜杠转义形式。
    """
    return ascii(内容)


@异常处理返回类型逻辑型
def 编码_USC2到ANSI(内容: str) -> str | Literal[False]:
    """还原 Python 转义序列，保留原有引号与未转义的中文。

    Args:
        内容: 包含 Python 转义序列的文本，例如字面量 \\u4e2d。表示换行的 \\n 也会被解析。
    """
    # 没有转义起点时，重新编码再解码只会还原原文。
    if type(内容) is str and "\\" not in 内容:
        return 内容
    return 内容.encode("ascii", errors="backslashreplace").decode("unicode_escape")


@异常处理返回类型逻辑型
def 编码_BASE64编码(内容: str | bytes) -> str | Literal[False]:
    """返回 Base64 文本，字符串输入先用 UTF-8 编码。

    Args:
        内容: 原始字节或文本。对二进制文件可直接传入其字节内容。

    Examples:
        from pyefun.文本 import 编码_BASE64编码, 编码_BASE64解码

        原文 = "测试"
        编码结果 = 编码_BASE64编码(原文)
        assert 编码_BASE64解码(编码结果) == 原文
        assert 编码_BASE64解码(编码结果, 返回字节集=True) == 原文.encode("utf-8")
    """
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
    """返回文本的十六进制 MD5 摘要，仅用于兼容旧数据。

    Args:
        内容: 待计算摘要的原文，空格和换行也参与计算。
        编码: 将文本转为字节时使用的编码，需与生成旧摘要时一致。
    """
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
    """使用 UTF-8 密钥和文本计算 HMAC-SHA256，返回 Base64 文本。

    Args:
        key: 用于计算消息认证码的密钥文本，按 UTF-8 转为字节。
        内容: 需要认证的消息原文，空白和换行也参与计算。
    """
    摘要 = hmac.digest(key.encode("utf-8"), 内容.encode("utf-8"), "sha256")
    return base64.b64encode(摘要).decode("ascii")


@异常处理返回类型逻辑型
def 加密_CRC32(内容: str) -> int | Literal[False]:
    """返回 UTF-8 字节的 CRC32 整数校验值。

    Args:
        内容: 要校验的字符串，编码成 UTF-8 后计算校验值。

    Returns:
        0 到 4294967295 的无符号整数。用 is False 区分计算失败与校验值 0。
    """
    return binascii.crc32(内容.encode("utf-8"))


@异常处理返回类型逻辑型
def 进制_十到二(十进制数: int) -> str | Literal[False]:
    """返回带 0b 前缀的二进制文本。

    Args:
        十进制数: 要转换的整数，负数的负号写在 0b 前面。
    """
    return bin(十进制数)


@异常处理返回类型逻辑型
def 进制_十到八(十进制数: int) -> str | Literal[False]:
    """返回带 0o 前缀的八进制文本。

    Args:
        十进制数: 要转换的整数，负数的负号写在 0o 前面。
    """
    return oct(十进制数)


@异常处理返回类型逻辑型
def 进制_十到十六(十进制长整数: int) -> str | Literal[False]:
    """返回带 0x 前缀的小写十六进制文本。

    Args:
        十进制长整数: 要转换的整数，负数的负号写在 0x 前面。
    """
    return hex(十进制长整数)


@异常处理返回类型逻辑型
def 进制_二到十(二进制文本: str) -> int | Literal[False]:
    """解析二进制整数，允许省略 0b 前缀。

    Args:
        二进制文本: 用 2 进制表示的整数文本，允许前置正负号。

    Returns:
        转换成功时返回整数。无效输入返回 False，检查失败时用 is False 以免与 0 混淆。
    """
    return int(二进制文本, base=2)


@异常处理返回类型逻辑型
def 进制_八到十(八进制文本: str) -> int | Literal[False]:
    """解析八进制整数，允许省略 0o 前缀。

    Args:
        八进制文本: 用 8 进制表示的整数文本，允许前置正负号。

    Returns:
        转换成功时返回整数。无效输入返回 False，检查失败时用 is False 以免与 0 混淆。
    """
    return int(八进制文本, base=8)


@异常处理返回类型逻辑型
def 进制_十六到十(十六进制文本: str) -> int | Literal[False]:
    """解析十六进制整数，允许省略 0x 前缀。

    Args:
        十六进制文本: 用 16 进制表示的整数文本，允许前置正负号。

    Returns:
        转换成功时返回整数。无效输入返回 False，检查失败时用 is False 以免与 0 混淆。
    """
    return int(十六进制文本, base=16)
