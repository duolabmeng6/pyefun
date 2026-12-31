"""按旧版日期标记格式化时间，不依赖操作系统的语言和日期格式设置。"""

import re
from datetime import datetime, timedelta
from functools import lru_cache

_月份 = (
    "January February March April May June July August September October November December".split()
)
_中文月 = "一 二 三 四 五 六 七 八 九 十 十一 十二".split()
_星期 = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
_本地格式 = {
    "zh": {
        "LT": "Ah点mm分",
        "LTS": "Ah点m分s秒",
        "L": "YYYY-MM-DD",
        "LL": "YYYY年M月D日",
        "LLL": "YYYY年M月D日Ah点mm分",
        "LLLL": "YYYY年M月D日ddddAh点mm分",
    },
    "en": {
        "LT": "h:mm A",
        "LTS": "h:mm:ss A",
        "L": "MM/DD/YYYY",
        "LL": "MMMM D, YYYY",
        "LLL": "MMMM D, YYYY h:mm A",
        "LLLL": "dddd, MMMM D, YYYY h:mm A",
    },
}
# 最后一个分组捕获固定文字、转义和日期标记之外的英文字母。
_标记 = re.compile(
    r"\[[^\[]*\]|\\.|YYYY|YY?|Qo?|Mo|M{1,4}|DDDo|Do|D{1,4}|do|d{1,4}|eo?|E{1,4}|wo|ww?"
    r"|A|hh?|HH?|mm?|ss?|S{1,9}|[xX]|zz?|ZZ?|LTS?|L{1,4}|(?P<字母>[A-Za-z])"
)


_两位数 = tuple(f"{数:02}" for 数 in range(60))
_不补零 = tuple(map(str, range(60)))
# 位置 0 是年份，1 到 6 是月、日、时、分、秒和十二小时制的时，7 是微秒，8 提供本地化标记。
_数字字段 = {"Y": "{0}", "YYYY": "{0}"}
for _位置, _标记名 in enumerate("MDHmsh", 1):
    _数字字段[_标记名] = "{%d}" % _位置
    _数字字段[_标记名 * 2] = "{%d:0>2}" % _位置
for _位数 in range(1, 7):
    _数字字段["S" * _位数] = "{7:.%d}" % _位数


_不补零字段 = re.compile(r"\{[1-6]\}")


class _模板:
    """复用排版规则，时刻、语言和时区都在输出时读取。"""

    def __init__(self, 模板: str):
        # 用户的花括号原样输出，只有正则识别的日期标记可以生成占位符。
        转义 = str.replace(模板, "{", "{{").replace("}", "}}")
        self.通用 = True
        排版 = _标记.sub(self._字段, 转义)
        self.数表 = _不补零
        # 只有整份模板都补零时才可直接查表，带花括号的原文不能参与替换。
        if "}" not in 转义 and ":0>2}" in 排版 and not _不补零字段.search(排版):
            排版, self.数表 = 排版.replace(":0>2}", "}"), _两位数
        self.排版 = 排版
        self.小数秒 = "{7:" in 排版
        self.有日历字段 = "{8:" in 排版

    def _字段(self, 匹配: re.Match[str]) -> str:
        标记 = 匹配[0]
        if 标记[0] == "[":
            return 标记[1:-1]
        if 标记[0] == "\\":
            return 标记[1:]
        if 标记 in _数字字段:
            return _数字字段[标记]
        # T 是 ISO 日期分隔符，其他字母可能是 Pendulum 专有标记，如 a、k、W。
        if 标记 not in ("YY", "Z", "ZZ", "T"):
            self.通用 = False
        if 匹配.lastgroup == "字母":
            return 标记
        # 例如 {8:dddd} 会在输出时调用 _日历字段.__format__("dddd")。
        return "{8:" + 标记 + "}"

    def 输出(self, 时间: datetime, 语言: str = "zh") -> str:
        时, 数表 = 时间.hour, self.数表
        return self.排版.format(
            时间.year,
            数表[时间.month],
            数表[时间.day],
            数表[时],
            数表[时间.minute],
            数表[时间.second],
            数表[时 % 12 or 12],
            f"{时间.microsecond:06}" if self.小数秒 else "",
            _日历字段(时间, 语言) if self.有日历字段 else None,
        )


_短模板 = lru_cache(maxsize=128)(_模板)


def _数字排版(时间: datetime, 模板: str) -> str | None:
    """仅复用与 Pendulum 一致的数字和时差规则，无时区时交给原库输出空偏移。"""
    if (
        type(模板) is str
        and len(模板) <= 256
        and 时间.tzinfo is not None
        and (规则 := _短模板(模板)).通用
    ):
        return 规则.输出(时间)
    return None


def _序数(数: int, 中文: bool) -> str:
    """英文序数在 11、12、13 结尾时统一使用 th。"""
    if 中文:
        return str(数)
    后缀 = "th" if 11 <= 数 % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(数 % 10, "th")
    return f"{数}{后缀}"


_无时区纪元 = datetime(1970, 1, 1)
_零偏移 = timedelta()
_一分钟 = timedelta(minutes=1)


def _时区标记(时间: datetime, 标记: str) -> str:
    """区分地区名、当地简称与数值偏移，时间戳向下取整到秒或毫秒。"""
    偏移 = 时间.utcoffset() or _零偏移
    if 标记 in ("X", "x"):
        间隔 = 时间.replace(tzinfo=None) - _无时区纪元 - 偏移
        整秒 = 间隔.days * 86400 + 间隔.seconds
        return str(整秒 if 标记 == "X" else 整秒 * 1000 + 间隔.microseconds // 1000)
    if 标记 in ("z", "zz"):
        名称 = 时间.tzname() or "UTC"
        if 名称.startswith(("UTC+", "UTC-")):
            名称 = 名称[3:]
        if 标记 == "z":
            return getattr(时间.tzinfo, "key", None) or 名称
        return 名称
    时, 分 = divmod(abs(偏移) // _一分钟, 60)
    符号 = "-" if 偏移 < _零偏移 else "+"
    分隔 = ":" if 标记 == "Z" else ""
    return f"{符号}{时:02}{分隔}{分:02}"


class _日历字段:
    """按模板要求计算星期、年内日、本地化标记或时区，无需逐次构建完整字段表。"""

    __slots__ = ("时间", "语言")

    def __init__(self, 时间: datetime, 语言: str):
        self.时间, self.语言 = 时间, 语言

    def __format__(self, 标记: str) -> str:
        时间, 语言 = self.时间, self.语言
        中文 = 语言 == "zh"
        if 标记[0] in "xXzZ":
            return _时区标记(时间, 标记)
        if 标记[0] == "L":
            return _格式化(时间, _本地格式[语言][标记], 语言)
        if 标记 == "YY":
            return str(时间.year)[2:]  # 旧版截去前两位，三位数年份也不补零。
        if 标记 == "A":
            return (("上午", "下午") if 中文 else ("AM", "PM"))[时间.hour // 12]
        if 标记 in ("MMM", "MMMM"):
            月 = 时间.month
            if 中文:
                return f"{月}月" if 标记 == "MMM" else _中文月[月 - 1] + "月"
            return _月份[月 - 1][:3] if 标记 == "MMM" else _月份[月 - 1]
        if 标记 in ("dd", "ddd", "dddd"):
            周几 = 时间.weekday()
            if 中文:
                return ("星期" if 标记 == "dddd" else "周") + "一二三四五六日"[周几]
            return _星期[周几] if 标记 == "dddd" else _星期[周几][: len(标记)]
        match 标记:
            case "Q" | "Qo":
                数 = (时间.month - 1) // 3 + 1
            case "Mo":
                数 = 时间.month
            case "Do":
                数 = 时间.day
            case "DDD" | "DDDD" | "DDDo":
                数 = 时间.toordinal() - datetime(时间.year, 1, 1).toordinal() + 1
                if 标记 == "DDDD":
                    return f"{数:03}"
            case "d" | "do":
                数 = (时间.weekday() + 1) % 7
            case "e" | "eo":
                周几 = 时间.weekday()
                # e 从 0 开始，eo 是从 1 开始的序数。
                数 = (周几 if 中文 else (周几 + 1) % 7) + (标记 == "eo")
            case "E":
                数 = 时间.weekday() + 1
            case "wo":
                数 = 时间.isocalendar().week
            case _:
                return 标记
        return _序数(数, 中文) if 标记.endswith("o") else str(数)


def _格式化(时间: datetime, 模板: str, 语言: str) -> str:
    """按 Pendulum 3 的常用日期标记返回文本，保留未知标记。

    Args:
        时间: 已选定显示时区的时间，无时区时按 UTC 计算时间戳。
        模板: 方括号内的文字原样保留，反斜杠转义紧随的一个字符。
        语言: zh 或 en，控制月份、星期、序数、上下午和本地格式。
    """
    if 模板 == "YYYY-MM-DD HH:mm:ss":
        return (
            f"{时间.year}-{_两位数[时间.month]}-{_两位数[时间.day]} "
            f"{_两位数[时间.hour]}:{_两位数[时间.minute]}:{_两位数[时间.second]}"
        )
    if 模板 == "YYYY-MM-DD":
        return f"{时间.year}-{_两位数[时间.month]}-{_两位数[时间.day]}"
    if 模板 == "HH:mm:ss":
        return f"{_两位数[时间.hour]}:{_两位数[时间.minute]}:{_两位数[时间.second]}"
    if 模板 in ("X", "x"):
        return _时区标记(时间, 模板)

    模板 = _本地格式[语言].get(模板, 模板)
    规则 = _短模板(模板) if type(模板) is str and len(模板) <= 256 else _模板(模板)
    return 规则.输出(时间, 语言)
