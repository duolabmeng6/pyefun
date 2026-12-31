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
_标记 = re.compile(
    r"\[[^\[]*\]|\\.|YYYY|YY?|Qo?|Mo|M{1,4}|DDDo|Do|D{1,4}|do|d{1,4}|eo?|E{1,4}|wo|ww?"
    r"|A|hh?|HH?|mm?|ss?|S{1,9}|[xX]|zz?|ZZ?|LTS?|L{1,4}"
)


_两位数 = tuple(f"{数:02}" for 数 in range(60))
_不补零 = tuple(map(str, range(60)))
# 位置 0 是年份，1 到 6 是月、日、时、分、秒和十二小时制的时，7 是六位微秒文本。
_数字字段 = {"Y": "{0}", "YYYY": "{0}"}
for _位置, _标记名 in enumerate("MDHmsh", 1):
    _数字字段[_标记名] = "{%d}" % _位置
    _数字字段[_标记名 * 2] = "{%d:0>2}" % _位置
for _位数 in range(1, 7):
    _数字字段["S" * _位数] = "{7:.%d}" % _位数


@lru_cache(maxsize=128)
def _数字模板(模板: str, 仅通用: bool) -> tuple[str, tuple[str, ...], bool] | None:
    """只复用数字字段的排版规则，日期、语言和时区不进入缓存。"""
    # Pendulum 还会解释 a、k、W 等标记。只共享两边规则相同的字符，
    # 再按完整标记检查，以免将 MMM 或 DDD 拆成数字字段。
    if 仅通用 and not re.fullmatch(r"[-YMDHhmsSTZ0-9\u4e00-\u9fff /:._\[\]\\]+", 模板):
        return None
    # 花括号在原模板中是普通文字，不能让 format 将它们解释成占位符。
    if "{" in 模板 or "}" in 模板:
        return None

    def 字段(匹配: re.Match[str]) -> str:
        标记 = 匹配[0]
        if 标记[0] == "[":
            return 标记[1:-1]
        if 标记[0] == "\\":
            return 标记[1:]
        return _数字字段[标记]

    try:
        排版 = _标记.sub(字段, 模板)
    except KeyError:
        return None
    # 小数秒按标记长度截取。月日时分秒都要求补零时直接使用两位数表。
    有小数秒 = "{7:" in 排版
    if ":0>2}" in 排版 and not re.search(r"\{[1-6]\}", 排版):
        return 排版.replace(":0>2}", "}"), _两位数, 有小数秒
    return 排版, _不补零, 有小数秒


def _数字排版(时间: datetime, 模板: str, 仅通用: bool = False) -> str | None:
    """无法用数字字段表达时，交回原有格式化方法。"""
    if type(模板) is str and len(模板) <= 256:
        规则 = _数字模板(模板, 仅通用)
        if 规则 is not None:
            排版, 数表, 有小数秒 = 规则
            时 = 时间.hour
            return 排版.format(
                时间.year,
                数表[时间.month],
                数表[时间.day],
                数表[时],
                数表[时间.minute],
                数表[时间.second],
                数表[时 % 12 or 12],
                f"{时间.microsecond:06}" if 有小数秒 else "",
            )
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

    中文 = 语言 == "zh"
    本地 = _本地格式[语言]
    模板 = 本地.get(模板, 模板)
    if (结果 := _数字排版(时间, 模板)) is not None:
        return 结果
    年, 月, 日 = 时间.year, 时间.month, 时间.day
    时, 分, 秒 = 时间.hour, 时间.minute, 时间.second
    周几 = 时间.weekday()
    周日为零 = (周几 + 1) % 7
    当地星期 = 周几 if 中文 else 周日为零
    星期名 = "一二三四五六日"[周几] if 中文 else _星期[周几]
    年内日 = 时间.toordinal() - datetime(年, 1, 1).toordinal() + 1
    季度 = (月 - 1) // 3 + 1
    数字 = {"M": 月, "D": 日, "H": 时, "h": 时 % 12 or 12, "m": 分, "s": 秒}
    序数 = {"Q": 季度, "M": 月, "D": 日, "DDD": 年内日, "d": 周日为零, "e": 当地星期 + 1}
    文字 = {
        "Y": str(年),
        "YYYY": str(年),
        "YY": str(年)[2:],  # 沿用旧版截去前两位的规则，三位数年份也不补零。
        "Q": str(季度),
        "MMM": f"{月}月" if 中文 else _月份[月 - 1][:3],
        "MMMM": _中文月[月 - 1] + "月" if 中文 else _月份[月 - 1],
        "DDD": str(年内日),
        "DDDD": f"{年内日:03}",
        "d": str(周日为零),
        "dd": "周" + 星期名 if 中文 else 星期名[:2],
        "ddd": "周" + 星期名 if 中文 else 星期名[:3],
        "dddd": "星期" + 星期名 if 中文 else 星期名,
        "e": str(当地星期),
        "E": str(周几 + 1),
        "A": (("上午", "下午") if 中文 else ("AM", "PM"))[时 // 12],
    }

    def 替换(匹配: re.Match[str]) -> str:
        标记 = 匹配[0]
        首字 = 标记[0]
        if 首字 == "[":
            return 标记[1:-1]
        if 首字 == "\\":
            return 标记[1:]
        if 标记 in 文字:
            return 文字[标记]
        if 标记.endswith("o"):
            数 = 时间.isocalendar().week if 标记 == "wo" else 序数[标记[:-1]]
            return _序数(数, 中文)
        if 首字 in 数字:
            return str(数字[首字]).zfill(len(标记))
        if 首字 == "S" and len(标记) <= 6:
            return f"{时间.microsecond:06}"[: len(标记)]
        if 首字 in "xXzZ":
            return _时区标记(时间, 标记)
        if 首字 == "L":
            return _格式化(时间, 本地[标记], 语言)
        return 标记

    return _标记.sub(替换, 模板)
