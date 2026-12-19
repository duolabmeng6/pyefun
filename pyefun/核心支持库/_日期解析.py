"""把旧日期接口支持的 ISO 和常用日期文本解析为带时区的标准库 datetime。"""

import re
from calendar import isleap
from datetime import date, datetime, time, timedelta, timezone

# 限定日期与时间的分隔符，并在交给 fromisoformat 前排除 Python 3.14 接受的 24:00。
_小时 = r"(?:[01]\d|2[0-3])"
_偏移 = rf"(?:Z|[+-]{_小时}(?::?\d{{2}})?)?"
_完整时刻 = _小时 + r"(?::\d{2}(?::\d{2}(?:[.,]\d+)?)?)?" + _偏移
_紧凑时刻 = _小时 + r"(?::\d{2}|\d{2}(?:\d{2}(?:[.,]\d+)?)?)?" + _偏移
_完整日期 = re.compile(
    r"(\d{4}-(?:\d{2}(?:-\d{2})?|\d{3}|W\d{2}(?:-\d)?))"
    rf"(?:[ T]({_完整时刻}))?",
    re.ASCII,
)
_紧凑日期 = re.compile(r"(\d{4}(?:\d{3,4}|W\d{2,3}))" rf"(?:[ T]({_紧凑时刻}))?", re.ASCII)
_仅时刻 = re.compile(rf"(?:T{_紧凑时刻}|(?=\d\d:){_完整时刻})", re.ASCII)
_年内日 = re.compile(r"(\d{4})-?(\d{3})")
_普通日期 = re.compile(
    r"(?:(\d{4})(?:[/:]?(\d{2})[/:]?(\d{2}))?)?"
    r"(?: ?(\d{1,2}):(\d{1,2})(?::(\d{1,2}))?(?:[.,](\d{1,9}))?)?",
    re.ASCII,
)


def _补全日期(日期: str) -> str:
    """将年内序号和省略日期的年月补成公历日期，兼容旧版的零周输入。"""
    if "W" in 日期:
        # 旧接口允许零周和星期零，分别回退一周和一天。其他越界值仍由标准库拒绝。
        年, 周日 = 日期.replace("-", "").split("W")
        周, 星期 = int(周日[:2]), int(周日[2:] or 1)
        基准 = date.fromisocalendar(int(年), 周 or 1, 星期 or 1)
        return (基准 - timedelta(weeks=int(周 == 0), days=int(星期 == 0))).isoformat()
    if 匹配 := _年内日.fullmatch(日期):
        年, 序号 = map(int, 匹配.groups())
        if not 1 <= 序号 <= 365 + isleap(年):
            raise ValueError(f"年内日越界：{日期}")
        return (date(年, 1, 1) + timedelta(days=序号 - 1)).isoformat()
    if len(日期) == 7:
        return 日期 + "-01"
    return 日期


def _解析(文本: str) -> datetime:
    """按 UTC 解析无时区文本。日期带有显式偏移时保留其数值和名称。"""
    if 文本 == "now":
        return datetime.now(timezone.utc)
    匹配 = _完整日期.fullmatch(文本) or _紧凑日期.fullmatch(文本)
    if 匹配:
        日期, 时刻 = 匹配.groups()
        结果 = datetime.fromisoformat(_补全日期(日期) + ("T" + 时刻 if 时刻 else ""))
        偏移 = 结果.utcoffset()
        if 偏移 is None or 文本.endswith("Z"):
            return 结果.replace(tzinfo=timezone.utc)
        # 显式零偏移沿用 +00:00，和未指定偏移的 UTC 区分。
        return 结果.replace(tzinfo=timezone(偏移, 结果.isoformat()[-6:]))
    if _仅时刻.fullmatch(文本):
        # 仅传时刻时沿用本地今天的日期，忽略时刻自带的时区。
        return datetime.combine(date.today(), time.fromisoformat(文本), timezone.utc)
    匹配 = _普通日期.fullmatch(文本)
    if not 文本 or not 匹配:
        raise ValueError(f"需要日期时间文本：{文本!r}")
    年, 月, 日, 时, 分, 秒, 小数 = 匹配.groups()
    当天 = date(int(年), int(月 or 1), int(日 or 1)) if 年 else date.today()
    微秒 = int((小数 or "")[:6].ljust(6, "0"))
    时刻 = time(int(时 or 0), int(分 or 0), int(秒 or 0), 微秒)
    return datetime.combine(当天, 时刻, timezone.utc)
