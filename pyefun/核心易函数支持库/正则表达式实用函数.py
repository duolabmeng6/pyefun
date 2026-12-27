"""常用格式检查。成功返回原文，失败返回 None。只检查格式，不验证数据真实性。"""

import re
from ipaddress import IPv4Address


def _连续字符(字符集: str) -> re.Pattern[str]:
    """显式写出首字符让引擎跳到匹配处。后面没有其他条件，可一次取完同类字符。"""
    return re.compile(rf"{字符集}{字符集}*+")


_基本区汉字 = _连续字符(r"[\u4e00-\u9fff]")
# 按十进制位数覆盖 0 至 255，只有单独的 0 可以零开头。
_IPv4段 = r"(?:[0-9]|[1-9][0-9]|1[0-9]{2}|2[0-4][0-9]|25[0-5])"
# 固定四段在编译时拼好，批量提取地址和端口时无需反复进入重复分组。
_IPv4格式 = re.compile(r"\.".join([_IPv4段] * 4))
_手机号码格式 = re.compile(r"1[3-9][0-9]{9}")
# 点和 @ 不能出现在分段内部，读完一段后无须回溯。
_邮箱格式 = re.compile(r"[\w+-]++(?:\.[\w+-]++)*+@[\w-]++(?:\.[\w-]++)++")
_身份证号码格式 = re.compile(
    r"[1-9][0-9]{5}[1-9][0-9]{3}(?:0[1-9]|1[0-2])(?:0[1-9]|[12][0-9]|3[01])[0-9]{3}[0-9Xx]"
)
_银行卡号格式 = re.compile(r"[1-9][0-9]{9,22}")
_URL格式 = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*+://\S++")
_用户名格式 = re.compile(r"[a-zA-Z0-9_]{3,20}")
_密码格式 = re.compile(r"[a-zA-Z0-9_]{6,20}")


def 正则匹配数字(数字: str) -> str | None:
    """要求全文为一个或多个 ASCII 数字。

    Args:
        数字: 只接受 0 至 9，不允许正负号、小数点或全角数字。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 数字 if str.isascii(数字) and str.isdecimal(数字) else None


def 正则匹配英文(英文: str) -> str | None:
    """要求全文为一个或多个英文字母。

    Args:
        英文: 仅接受大小写英文字母，不允许空格、数字或标点。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 英文 if str.isascii(英文) and str.isalpha(英文) else None


def 正则匹配中文(中文: str) -> str | None:
    """要求全文为一个或多个基本区汉字。

    Args:
        中文: 仅接受 U+4E00 至 U+9FFF 范围内的字符，中文标点也会导致匹配失败。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 中文 if _基本区汉字.fullmatch(中文) else None


def 正则匹配手机号码(手机号: str) -> str | None:
    """检查中国大陆 11 位手机号码的前两位和长度。

    Args:
        手机号: 以 13 至 19 开头的 11 位数字文本，不带国家代码、空格或短横线。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 手机号 if _手机号码格式.fullmatch(手机号) else None


def 正则匹配邮箱(邮箱: str) -> str | None:
    """检查常见邮箱格式，允许用户名中的点、加号和下划线。

    Args:
        邮箱: 要检查的完整地址，域名需要包含点。只检查写法，不验证邮箱是否存在。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 邮箱 if _邮箱格式.fullmatch(邮箱) else None


def 正则匹配身份证号码(身份证号码: str) -> str | None:
    """检查 18 位身份证号的结构与月日范围，不核验校验位。

    Args:
        身份证号码: 最后一位可以是数字或 X、x。月份和日期独立检查，不能据此判断日期是否真实。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 身份证号码 if _身份证号码格式.fullmatch(身份证号码) else None


def 正则匹配银行卡号(银行卡号: str) -> str | None:
    """匹配首位非零的 10 至 23 位数字串。

    Args:
        银行卡号: 直接传入连续的数字文本。若含空格或短横线，请先移除这些分隔符。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 银行卡号 if _银行卡号格式.fullmatch(银行卡号) else None


def 正则匹配邮政编码(邮政编码: str) -> str | None:
    """匹配六位邮政编码，允许前导零。

    Args:
        邮政编码: 六位连续的 ASCII 数字。传字符串以保留开头的零。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 正则匹配数字(邮政编码) if str.__len__(邮政编码) == 6 else None


def 正则匹配IP地址(IP地址: str) -> str | None:
    """检查点分十进制 IPv4 地址，各段取值为 0 至 255。

    Args:
        IP地址: 需要四段十进制数字，除单独的 0 外不允许前导零。不能附带端口号。

    Returns:
        整串符合格式时返回原文，否则返回 None。

    Examples:
        from pyefun.文本 import 正则匹配IP地址

        assert 正则匹配IP地址("192.0.2.5") == "192.0.2.5"
        assert 正则匹配IP地址("192.0.2.256") is None
    """
    if type(IP地址) is str:
        return IP地址 if _IPv4格式.fullmatch(IP地址) else None
    # 沿用标准库对字符串子类、四字节地址和整数的处理。
    try:
        IPv4Address(IP地址)
    except ValueError:
        return None
    return IP地址


def 正则匹配URL(URL: str) -> str | None:
    """检查带协议、双斜杠和非空地址的 URL，不发起请求。

    Args:
        URL: 需包含协议名和 ://，后续地址不能有空白字符。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return URL if _URL格式.fullmatch(URL) else None


def 正则匹配用户名(用户名: str) -> str | None:
    """匹配由英文字母、数字或下划线组成的 3 至 20 位用户名。

    Args:
        用户名: 要整串检查的用户名，大小写字母、数字或下划线均可开头。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 用户名 if _用户名格式.fullmatch(用户名) else None


def 正则匹配密码(密码: str) -> str | None:
    """检查旧版 6 至 20 位字母、数字和下划线格式，不评估密码强度。

    Args:
        密码: 要整串检查的文本。大小写字母、数字和下划线可单独使用或混合使用。

    Returns:
        整串符合格式时返回原文，否则返回 None。
    """
    return 密码 if _密码格式.fullmatch(密码) else None
