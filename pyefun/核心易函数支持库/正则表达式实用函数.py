"""常用格式检查。成功返回原文，失败返回 None。只检查格式，不验证数据真实性。"""

import re
from ipaddress import IPv4Address

_基本区汉字 = re.compile(r"[\u4e00-\u9fff]+")
# 按十进制位数覆盖 0 至 255，只有单独的 0 可以零开头。
_IPv4段 = r"(?:[0-9]|[1-9][0-9]|1[0-9]{2}|2[0-4][0-9]|25[0-5])"
_IPv4格式 = re.compile(rf"{_IPv4段}(?:\.{_IPv4段}){{3}}")


def _整串匹配(表达式: str, 内容: str) -> str | None:
    return 内容 if re.fullmatch(表达式, 内容) else None


def 正则匹配数字(数字: str) -> str | None:
    """要求全文为一个或多个 ASCII 数字。"""
    return 数字 if str.isascii(数字) and str.isdecimal(数字) else None


def 正则匹配英文(英文: str) -> str | None:
    """要求全文为一个或多个英文字母。"""
    return 英文 if str.isascii(英文) and str.isalpha(英文) else None


def 正则匹配中文(中文: str) -> str | None:
    """要求全文为一个或多个基本区汉字。"""
    return 中文 if _基本区汉字.fullmatch(中文) else None


def 正则匹配手机号码(手机号: str) -> str | None:
    """检查中国大陆 11 位手机号码的前两位和长度。"""
    return _整串匹配(r"1[3-9][0-9]{9}", 手机号)


def 正则匹配邮箱(邮箱: str) -> str | None:
    """检查常见邮箱格式，允许用户名中的点、加号和下划线。"""
    return _整串匹配(r"[\w+-]+(?:\.[\w+-]+)*@[\w-]+(?:\.[\w-]+)+", 邮箱)


def 正则匹配身份证号码(身份证号码: str) -> str | None:
    """检查 18 位身份证号的结构与月日范围，不核验校验位。"""
    return _整串匹配(
        r"[1-9][0-9]{5}[1-9][0-9]{3}(?:0[1-9]|1[0-2])(?:0[1-9]|[12][0-9]|3[01])[0-9]{3}[0-9Xx]",
        身份证号码,
    )


def 正则匹配银行卡号(银行卡号: str) -> str | None:
    """匹配首位非零的 10 至 23 位数字串。"""
    return _整串匹配(r"[1-9][0-9]{9,22}", 银行卡号)


def 正则匹配邮政编码(邮政编码: str) -> str | None:
    """匹配六位邮政编码，允许前导零。"""
    return 正则匹配数字(邮政编码) if str.__len__(邮政编码) == 6 else None


def 正则匹配IP地址(IP地址: str) -> str | None:
    """检查点分十进制 IPv4 地址，各段取值为 0 至 255。"""
    if type(IP地址) is str:
        return IP地址 if _IPv4格式.fullmatch(IP地址) else None
    # 沿用标准库对字符串子类、四字节地址和整数的处理。
    try:
        IPv4Address(IP地址)
    except ValueError:
        return None
    return IP地址


def 正则匹配URL(URL: str) -> str | None:
    """检查带协议、双斜杠和非空地址的 URL，不发起请求。"""
    return _整串匹配(r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s]+", URL)


def 正则匹配用户名(用户名: str) -> str | None:
    """匹配由英文字母、数字或下划线组成的 3 至 20 位用户名。"""
    return _整串匹配(r"[a-zA-Z0-9_]{3,20}", 用户名)


def 正则匹配密码(密码: str) -> str | None:
    """检查旧版 6 至 20 位字母、数字和下划线格式，不评估密码强度。"""
    return _整串匹配(r"[a-zA-Z0-9_]{6,20}", 密码)
