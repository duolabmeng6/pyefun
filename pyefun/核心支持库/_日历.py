"""标准库日期对象及区间。年月日按当地日历移动，时分秒按实际流逝时间移动。"""

from __future__ import annotations

import calendar
import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta, timezone
from functools import cached_property
from typing import Self
from zoneinfo import ZoneInfo

from ._时间格式 import _格式化

_语言 = "en"
_纪元 = datetime(1970, 1, 1, tzinfo=UTC)


# Python 3.14 的 fromisoformat 接受 24:00:00，旧接口把它交给 Pendulum 处理。
# 小数和时区的起始符号不同，各段匹配后无需回溯，保留分组供构造偏移名使用。
_标准日期 = re.compile(
    r"\d{4}-\d\d-\d\d(?:[ T](?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
    r"(?:\.\d{1,6}+)?+(Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)?+)?+",
    re.ASCII,
)


def _设置语言(名称: str) -> None:
    global _语言
    语言 = 名称.lower().replace("-", "_").split("_")[0]
    if 语言 not in {"zh", "en"}:
        raise ValueError("内置语言为 zh 和 en，其他语言请安装 pyefun[time]")
    _语言 = 语言


def _时间戳转UTC(秒: int) -> datetime:
    # timedelta 的前两项是天、秒。按纪元直接加秒，不受平台时间戳范围和系统闰秒表影响。
    return _纪元 + timedelta(0, 秒)


def _当地时间(值: _时刻) -> _时刻:
    # 重叠时取较晚的时刻，跳过的钟点按跳变幅度向前移，均沿用原接口约定。
    if isinstance(值.tzinfo, ZoneInfo):
        前, 后 = 值.replace(fold=0), 值.replace(fold=1)
        if 前.utcoffset() != 后.utcoffset():
            return max(前.astimezone(UTC), 后.astimezone(UTC)).astimezone(值.tzinfo)
    return 值


class _时刻(datetime):
    """保留中文封装和常见区间调用依赖的日期属性。"""

    @classmethod
    def 创建(cls, 输入: str | int) -> Self:
        if isinstance(输入, int):
            时间 = _时间戳转UTC(输入).astimezone(ZoneInfo("Asia/Shanghai"))
        elif type(输入) is str and (匹配 := _标准日期.fullmatch(输入)):
            # 完整日期无需补全或逐项拷贝。给无偏移文本补 UTC 后缀，直接构造子类。
            偏移名 = 匹配[1]
            if not 偏移名:
                return cls.fromisoformat(输入 + ("T00:00:00Z" if len(输入) == 10 else "Z"))
            结果 = cls.fromisoformat(输入)
            if 偏移名 == "Z":
                return 结果
            # 显式零偏移仍叫 +00:00，包括输入 -00:00 的情况。
            偏移 = 结果.utcoffset()
            assert 偏移 is not None
            return 结果.replace(tzinfo=timezone(偏移, 偏移名 if 偏移 else "+00:00"))
        else:
            from ._日期解析 import _解析

            时间 = _解析(输入)
        # 在部分 Python 版本中，子类的 combine 会丢掉回拨后的 fold=1。
        return cls(
            时间.year,
            时间.month,
            时间.day,
            时间.hour,
            时间.minute,
            时间.second,
            时间.microsecond,
            时间.tzinfo,
            fold=时间.fold,
        )

    @property
    def int_timestamp(self) -> int:
        差值 = datetime.__sub__(self, _纪元)
        return 差值.days * 86400 + 差值.seconds

    @property
    def timezone_name(self) -> str:
        if isinstance(self.tzinfo, ZoneInfo):
            return self.tzinfo.key or ""
        return (self.tzname() or "").removeprefix("UTC") or "UTC"

    @property
    def day_of_year(self) -> int:
        return self.timetuple().tm_yday

    @property
    def week_of_month(self) -> int:
        return (self.replace(day=1).weekday() + self.day - 1) // 7 + 1

    @property
    def week_of_year(self) -> int:
        return self.isocalendar().week

    @property
    def days_in_month(self) -> int:
        return calendar.monthrange(self.year, self.month)[1]

    def to_date_string(self) -> str:
        return "%d-%02d-%02d" % (self.year, self.month, self.day)

    def to_datetime_string(self) -> str:
        return self.format("YYYY-MM-DD HH:mm:ss")

    def to_iso8601_string(self) -> str:
        文本 = self.isoformat()
        return 文本.removesuffix("+00:00") + "Z" if self.tzinfo is UTC else 文本

    def format(self, fmt: str, locale: str | None = None) -> str:
        return _格式化(self, fmt, locale or _语言)

    def on(self, year: int, month: int, day: int) -> _时刻:
        return _当地时间(self.replace(year=year, month=month, day=day))

    def at(self, hour: int, minute: int = 0, second: int = 0, microsecond: int = 0) -> _时刻:
        return _当地时间(
            self.replace(hour=hour, minute=minute, second=second, microsecond=microsecond)
        )

    def add(
        self,
        years: int = 0,
        months: int = 0,
        weeks: int = 0,
        days: int = 0,
        hours: int = 0,
        minutes: int = 0,
        seconds: float = 0,
        microseconds: int = 0,
    ) -> _时刻:
        当前 = self
        if years or months:
            年, 月 = divmod(self.month - 1 + months + 12 * years, 12)
            月首 = self.replace(year=self.year + 年, month=月 + 1, day=1)
            当前 = 月首.replace(day=min(self.day, 月首.days_in_month))
        时长 = timedelta(hours=hours, minutes=minutes, seconds=seconds, microseconds=microseconds)
        if years or months or weeks or days:
            return _当地时间(当前 + timedelta(weeks=weeks, days=days) + 时长)
        return (当前.astimezone(UTC) + 时长).astimezone(self.tzinfo)

    def in_timezone(self, tz: str) -> _时刻:
        return self.astimezone(UTC if tz == "UTC" else ZoneInfo(tz))

    def subtract(self, **单位: int) -> _时刻:
        return self.add(**{k: -v for k, v in 单位.items()})

    def diff_for_humans(self) -> str:
        from ._时间间隔 import _友好时间

        return _友好时间(self, datetime.now(UTC), _语言)


class _区间:
    """以起点为锚点按日历递增或递减，月末截短不影响下一个月。"""

    def __init__(self, start: _时刻, end: _时刻):
        self.start = start
        self.end = end

    @cached_property
    def _分量(self) -> dict[str, int]:
        from ._时间间隔 import _间隔

        return _间隔(self.start, self.end)

    def in_years(self) -> int:
        return self._分量["years"]

    def in_months(self) -> int:
        return self._分量["months"]

    def in_weeks(self) -> int:
        return self._分量["weeks"]

    def in_days(self) -> int:
        return self._分量["days"]

    def in_hours(self) -> int:
        return self._分量["hours"]

    def in_minutes(self) -> int:
        return self._分量["minutes"]

    def in_seconds(self) -> int:
        return self._分量["seconds"]

    def total_seconds(self) -> float:
        return (self.end.astimezone(UTC) - self.start.astimezone(UTC)).total_seconds()

    def __iter__(self) -> Iterator[_时刻]:
        return self.range("days")

    def range(self, unit: str, amount: int = 1) -> Iterator[_时刻]:
        if amount <= 0:
            raise ValueError("迭代步长必须为正数")
        起点, 终点 = self.start, self.end
        正向 = 起点 <= 终点
        步长 = amount if 正向 else -amount
        当前 = 起点
        i = 0
        while 当前 <= 终点 if 正向 else 当前 >= 终点:
            yield 当前
            if 当前 == 终点:
                break
            i += 步长
            当前 = 起点.add(**{unit: i})
