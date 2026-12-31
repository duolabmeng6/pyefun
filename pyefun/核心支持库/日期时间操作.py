"""日期时间的创建、格式化、日历运算和区间遍历。"""

from __future__ import annotations

import re
import time
from builtins import str as _str
from collections.abc import Iterable as Interval
from copy import copy
from datetime import UTC as _UTC
from datetime import datetime as _datetime
from functools import cache
from importlib import import_module
from types import ModuleType
from typing import TYPE_CHECKING, Self

from ._日历 import _时间戳转UTC, _区间, _时刻, _标准日期, _设置语言
from ._日历 import _纪元 as _UTC纪元
from ._时间格式 import _数字排版

__all__ = [
    "date",
    "now",
    "创建日期时间",
    "取现行时间",
    "取现行时间2",
    "取现行时间戳",
    "日期到时间戳",
    "日期时间",
    "时间_设置语言包",
    "时间迭代",
]

if TYPE_CHECKING:
    from ._日历 import _时刻 as DateTime
else:
    # 运行时提供可解析的抽象标注，不因查看签名而导入 Pendulum。
    DateTime = _datetime


@cache
def _兼容库() -> ModuleType | None:
    """保留已安装 Pendulum 的应用依赖的对象类型及扩展方法。"""
    try:
        return import_module("pendulum")
    except ModuleNotFoundError as 错误:
        if 错误.name != "pendulum":
            raise
        return None


def _选装时间戳(库: ModuleType, 秒: int) -> DateTime:
    """只在原版 Pendulum 上直接换算，定制方法、整数子类和越界错误仍交给原库。"""
    global _最近的上海时区
    if (
        type(秒) is int
        and getattr(库, "__name__", None) == "pendulum"
        and getattr(库.datetime, "__module__", None) == "pendulum"
        and getattr(库.timezone, "__module__", None) == "pendulum"
        and getattr(库.DateTime, "__module__", None) == "pendulum.datetime"
        and getattr(库.DateTime.add, "__module__", None) == "pendulum.datetime"
        and getattr(库.DateTime.in_timezone, "__module__", None) == "pendulum.datetime"
    ):
        try:
            当地 = _时间戳转UTC(秒).astimezone(库.timezone("Asia/Shanghai"))
        except OverflowError:
            pass  # 保留原库的越界异常信息。
        else:
            # Pendulum 的时区子类只用弱引用缓存。逐行导出时保留一个引用，避免每行重读时区文件。
            # 每次仍调用库.timezone，清理时区缓存后以库返回的新对象为准。
            _最近的上海时区 = 当地.tzinfo
            # 夏令时回拨会出现两个相同的钟面时间，fold 区分它们。
            return 库.DateTime(
                当地.year,
                当地.month,
                当地.day,
                当地.hour,
                当地.minute,
                当地.second,
                tzinfo=当地.tzinfo,
                fold=当地.fold,
            )
    起点 = 库.datetime(1970, 1, 1, tz="UTC")
    return 起点.add(seconds=秒).in_timezone("Asia/Shanghai")


def _选装时刻(库: ModuleType, 文本: str) -> DateTime:
    """用 Pendulum 原生类型构造完整的 UTC 日期，保留原解析器的其他行为。"""
    解析 = 库.parse
    # 无偏移或 Z 结尾时，Pendulum 3 使用 UTC 单例和 fold=1。显式 ±HH:MM
    # 会生成不同的固定时区，即使偏移为零也必须交回原库。
    if (
        type(文本) is _str
        and 10 <= len(文本) <= 27
        and "+" not in 文本
        and 文本.find("-", 10) < 0
        and _标准日期.fullmatch(文本)
        and 解析 is getattr(getattr(库, "parser", None), "parse", None)
        and getattr(库.datetime, "__module__", None) == "pendulum"
        and getattr(库.DateTime, "__module__", None) == "pendulum.datetime"
    ):
        try:
            值 = _datetime.fromisoformat(文本)
        except ValueError:
            pass  # 无效日期仍由原库决定错误类型及消息。
        else:
            return 库.DateTime(
                值.year,
                值.month,
                值.day,
                值.hour,
                值.minute,
                值.second,
                值.microsecond,
                tzinfo=库.UTC,
                fold=1,
            )
    时间 = 解析(文本)
    if isinstance(时间, 库.DateTime):
        return 时间
    raise ValueError("需要一个日期时间，不能使用时长或区间")


def 时间_设置语言包(名称: str = "zh") -> None:
    """设置友好时间和格式化语言。内置 zh、en，安装 pyefun[time] 后可用其他语言。

    Args:
        名称: 语言代码，例如中文用 `zh`，英文用 `en`。此设置会影响后续格式化。

    Raises:
        ValueError: 当前时间库不支持指定语言。设置失败后保留原语言。
    """
    if (pendulum := _兼容库()) is None:
        _设置语言(名称)
    else:
        pendulum.set_locale(名称)


class 日期时间:
    """封装带时区的时间对象，设置和增减操作会修改自身并返回自身。

    Args:
        str: ISO 日期时间文本、"now" 或 Unix 秒时间戳。完整日期时间的时区偏移会被
            保留，无偏移文本和 "now" 使用 UTC。只传时刻时，取本地今天的日期并忽略偏移，
            按 UTC 解释。整数按上海时区显示。

    Examples:
        >>> from pyefun.时间 import 日期时间
        >>> 日期时间("2024-01-31").增减日期时间(months=1).取日期()
        '2024-02-29'
    """

    def __init__(self, str: str | int = "now") -> None:
        pendulum = _兼容库()
        if pendulum is None:
            self.t = _时刻.now(_UTC) if type(str) is _str and str == "now" else _时刻.创建(str)
        elif isinstance(str, int):
            self.t = _选装时间戳(pendulum, str)
        else:
            self.t = _选装时刻(pendulum, str)

    def 到文本(self, format: str = "YYYY-MM-DD HH:mm:ss") -> str:
        """使用日期标记输出文本，例如 YYYY年MM月DD日。方括号中的文字原样保留。

        Args:
            format: 日期格式模板，默认 `YYYY-MM-DD HH:mm:ss`。大写 MM 表示月份，小写 mm 表示分钟。

        Examples:
            from pyefun.时间 import 日期时间

            开始 = 日期时间("2025-06-03T08:09:00")
            assert 开始.到文本("MM月DD日 HH:mm") == "06月03日 08:09"
        """
        时间 = self.t
        if type(时间) is _时刻:
            return 时间.format(format)
        # 只对已核对的 Pendulum 3 实现复用数字模板。子类、自定义排版器
        # 或库升级后内部结构改变时，继续调用对象自身的 format。
        排版 = 时间.format
        if (
            (库 := _兼容库()) is not None
            and type(时间) is 库.DateTime
            and getattr(排版, "__module__", None) == "pendulum.mixins.default"
            and type(getattr(时间, "_formatter", None)).__module__
            == "pendulum.formatting.formatter"
            and (结果 := _数字排版(时间, format)) is not None
        ):
            return 结果
        return 排版(format)

    def 取时间戳(self) -> int:
        """返回 Unix 时间戳，单位为秒。"""
        return self.t.int_timestamp

    def 取日期(self) -> str:
        """返回年月日文本，例如 2024-02-29。早于公元 1000 年时，年份可能不足四位。

        需要固定四位年份时，用 `日期对象.datetime().date().isoformat()`。
        """
        return self.t.to_date_string()

    def 取年(self) -> int:
        """返回公历年份。"""
        return self.t.year

    def 取月(self) -> int:
        """返回月份，范围为 1 至 12。"""
        return self.t.month

    def 取日(self) -> int:
        """返回当月的第几天，从 1 开始。"""
        return self.t.day

    def 取小时(self) -> int:
        """返回 24 小时制的小时数。"""
        return self.t.hour

    def 取分钟(self) -> int:
        """返回当前小时内的分钟数。"""
        return self.t.minute

    def 取秒(self) -> int:
        """返回当前分钟内的秒数。"""
        return self.t.second

    def 取微秒(self) -> int:
        """返回当前秒内的微秒数。"""
        return self.t.microsecond

    def 取微妙(self) -> int:
        """兼容旧版拼写，等同于取微秒。"""
        return self.取微秒()

    def 取每周的第几天(self) -> int:
        """沿用 1.x 的编号，星期日为 0，星期一至星期六为 1 至 6。"""
        return self.t.isoweekday() % 7

    def 取每年的第几天(self) -> int:
        """返回当年的第几天，从 1 开始。"""
        return self.t.day_of_year

    def 取每月的第几周(self) -> int:
        """返回当月的第几周，每周从星期一开始。"""
        return self.t.week_of_month

    def 取每年的第几周(self) -> int:
        """返回 ISO 周数，年初或年末可能属于相邻年份的周。"""
        return self.t.week_of_year

    def 取月天数(self) -> int:
        """返回当月总天数。"""
        return self.t.days_in_month

    def 设置年月日(
        self, year: int | None = None, month: int | None = None, day: int | None = None
    ) -> Self:
        """替换年月日。省略或传 None 的字段保持原值。

        Args:
            year: 目标公历年，范围 1 至 9999。
            month: 目标月份，范围 1 至 12。
            day: 目标日期，从 1 开始，不能超出该月天数。

        Returns:
            修改后的当前对象，可继续链式调用。需要保留原值时先调用 `copy()`。

        Raises:
            ValueError: 调整后的日期无效，例如将 1 月 31 日的月份直接改为 2 月。
        """
        self.t = self.t.on(
            self.t.year if year is None else int(year),
            self.t.month if month is None else int(month),
            self.t.day if day is None else int(day),
        )
        return self

    def 设置时分秒(self, hour: int = 0, minute: int = 0, second: int = 0) -> Self:
        """设置时分秒，省略的字段和微秒都置零。

        Args:
            hour: 24 小时制的小时数，范围 0 至 23。
            minute: 分钟数，范围 0 至 59。
            second: 整秒数，范围 0 至 59。

        Returns:
            修改后的当前对象，可继续链式调用。需要保留原值时先调用 `copy()`。

        Raises:
            ValueError: 小时、分钟或秒超出有效范围。
        """
        self.t = self.t.at(hour, minute, second)
        return self

    def 增减日期时间(
        self,
        years: int = 0,
        months: int = 0,
        weeks: int = 0,
        days: int = 0,
        hours: int = 0,
        minutes: int = 0,
        seconds: int = 0,
    ) -> Self:
        """先调整年月，再调整周和天，最后调整时分秒。各项为负数时向前推算。

        Args:
            years: 增减的日历年数，闰日遇平年会调整至 2 月末。
            months: 增减的日历月数，目标月无对应日期时取月末。
            weeks: 增减的周数，每周按 7 天计算。
            days: 增减的天数，可与周数叠加。
            hours: 增减的小时数，可以跨日。
            minutes: 增减的分钟数，例如 -30 表示提前半小时。
            seconds: 增减的秒数，可以跨分钟。

        Returns:
            修改后的当前对象，可继续链式调用。需要保留原值时先调用 `copy()`。

        Examples:
            from pyefun.时间 import 日期时间

            起点 = 日期时间("2024-01-31")
            到期 = 起点.copy().增减日期时间(months=1)
            assert 到期.取日期() == "2024-02-29"
            assert 起点.取日期() == "2024-01-31"
        """
        self.t = self.t.add(
            years=years,
            months=months,
            weeks=weeks,
            days=days,
            hours=hours,
            minutes=minutes,
            seconds=seconds,
        )
        return self

    def 取时间间隔(self, datetime: _datetime | 日期时间) -> dict[str, int]:
        """返回从自身到目标时间的有向间隔，目标较早时数值为负。

        Args:
            datetime: 另一个日期时间对象或带时区的 Python datetime。

        Returns:
            分别用整年、月、日、时、分、秒、周表示的总间隔。两小时的
            间隔对应 hours=2、minutes=120 和 seconds=7200。

        Examples:
            from pyefun.时间 import 日期时间

            开始 = 日期时间("2025-03-01T08:00:00")
            结束 = 日期时间("2025-03-01T09:30:00")
            assert 开始.取时间间隔(结束)["minutes"] == 90
            assert 结束.取时间间隔(开始)["seconds"] == -5400
        """
        目标 = datetime.t if isinstance(datetime, 日期时间) else datetime
        if isinstance(self.t, _时刻):
            from ._时间间隔 import _间隔

            return _间隔(self.t, 目标)
        间隔 = self.t.diff(目标, abs=False)
        return {
            "years": 间隔.in_years(),
            "months": 间隔.in_months(),
            "days": 间隔.in_days(),
            "hours": 间隔.in_hours(),
            "minutes": 间隔.in_minutes(),
            "seconds": 间隔.in_seconds(),
            "weeks": 间隔.in_weeks(),
        }

    def 取友好时间(self) -> str:
        """使用当前语言描述相对于现在的时间，例如“3 天前”。"""
        return self.t.diff_for_humans()

    def datetime(self) -> DateTime:
        """返回 datetime 子类实例。装有 Pendulum 时仍为其 DateTime 类型。"""
        return self.t

    def copy(self) -> Self:
        """创建可独立调整的副本。"""
        return copy(self)

    def __str__(self) -> str:
        return self.到文本()


def 取现行时间戳() -> int:
    """返回当前 Unix 时间戳，单位为秒。"""
    return int(time.time())


_纪元 = _datetime(1970, 1, 1)


def 日期到时间戳(str: str | int = "now") -> int:
    """将日期时间文本或 Unix 秒时间戳转换为整数秒，默认使用当前时间。

    Args:
        str: ISO 日期时间文本、`"now"` 或整数秒。未带时区偏移的文本按 UTC 解释。

    Examples:
        from pyefun.时间 import 日期到时间戳

        assert 日期到时间戳("1970-01-01T00:00:00Z") == 0
        assert 日期到时间戳("1970-01-01T08:00:00+08:00") == 0
    """
    # 仅处理 UTC 和上海本地时间都能表示的整数秒，保留越界和子类行为。
    if type(str) is int and -62_135_596_800 <= str <= 253_402_271_999:
        return str
    if type(str) is _str and len(str) >= 10 and _标准日期.fullmatch(str):
        try:
            时刻 = _datetime.fromisoformat(str)
            差值 = 时刻 - (_UTC纪元 if 时刻.tzinfo else _纪元)
        except ValueError:
            pass  # 让原解析器决定是否接受及抛出哪种异常。
        else:
            # 无偏移文本一直按 UTC 解释，避免 timestamp() 使用系统本地时区。
            return 差值.days * 86_400 + 差值.seconds
    if type(str) is _str and str == "now" and _兼容库() is None:
        # 直接从系统时钟取 UTC 秒，整除与内置时刻一样向下取整。选装库可能有独立时钟。
        return time.time_ns() // 1_000_000_000
    return 日期时间(str).取时间戳()


def 取现行时间() -> 日期时间:
    """返回当前 UTC 日期时间。"""
    return 日期时间()


_预设格式 = {
    1: "%Y-%m-%d %H:%M:%S",
    2: "%Y-%m-%d",
    3: "%H:%M:%S",
    4: "%Y年%m月%d日%H时%M分%S秒",
}


def 取现行时间2(格式: int | str, 自定义: bool = False) -> str | None:
    """按系统本地时区返回当前时间文本。

    Args:
        格式: 1 表示日期和时间，2 表示日期，3 表示时间，4 表示中文年月日时分秒。
        自定义: 为真时改用 strftime 格式串，例如 "%Y-%m-%d"。

    Returns:
        格式化文本。未启用自定义且预设编号无效时返回 None。
    """
    if 自定义:
        if not isinstance(格式, str):
            raise TypeError("自定义格式必须为字符串")
        模板 = 格式
    elif isinstance(格式, int) and 格式 in _预设格式:
        模板 = _预设格式[格式]
    else:
        return None
    时刻 = time.localtime()
    if 模板.isascii():
        return time.strftime(模板, 时刻)
    if type(模板) is str and 模板 == _预设格式[4]:
        # 一次取齐数字，仍由系统处理年份宽度，中文不交给 C 运行库。
        年, 月, 日, 时, 分, 秒 = time.strftime("%Y %m %d %H %M %S", 时刻).split()
        return f"{年}年{月}月{日}日{时}时{分}分{秒}秒"
    # Windows 3.11 的 C 运行库可能无法按当前区域设置处理中文格式字面量。
    # 保留连续的 ASCII 格式指令，非 ASCII 文本直接拼接。
    return "".join(
        time.strftime(片段, 时刻) if 片段.isascii() else 片段
        for 片段 in re.findall(r"[\x00-\x7f]+|[^\x00-\x7f]+", 模板)
    )


def now() -> 日期时间:
    """兼容旧版英文调用，等同于取现行时间。"""
    return 取现行时间()


def 创建日期时间(timestr: str | int) -> 日期时间:
    """从日期时间文本或 Unix 秒时间戳创建日期时间对象。

    Args:
        timestr: ISO 日期时间文本、`"now"` 或整数秒时间戳。无时区的文本按 UTC 解释，时间戳按上海时区显示。
    """
    return 日期时间(timestr)


def 时间迭代(start: str, end: str) -> Interval[DateTime]:
    """按两个日期时间创建可逐步遍历的区间。

    Args:
        start: 区间的起始日期或时间，迭代时首先得到此时刻。
        end: 区间的截止日期或时间。早于起点时按时间倒序遍历。

    Returns:
        可迭代的时间区间，用 `range("days")` 逐日取值，步长恰好到达终点时包含终点。
        步长须为正数，传入零或负数会在迭代时抛出 ValueError。倒序请交换起点和终点。

    Examples:
        from pyefun.时间 import 时间迭代

        区间 = 时间迭代("2024-02-28", "2024-03-01")
        日期 = [时刻.to_date_string() for 时刻 in 区间.range("days")]
        assert 日期 == ["2024-02-28", "2024-02-29", "2024-03-01"]
    """
    起点, 终点 = 日期时间(start).t, 日期时间(end).t
    if _兼容库() is None:
        return _区间(起点, 终点)
    from ._可选区间 import _兼容区间

    return _兼容区间(起点, 终点)


def date(format: str, timestr: str | int = "now") -> str:
    """按 Y、m、d、H、i、s 依次替换年月日时分秒，各部分不补零。

    Args:
        format: 使用单字符标记的模板，例如 `Y-m-d H:i:s`。模板中所有同名字符都会替换。
        timestr: ISO 日期时间文本、`"now"` 或整数秒时间戳。无时区的文本按 UTC 解释，时间戳按上海时区显示。

    Examples:
        from pyefun.时间 import date

        assert date("Y-m-d H:i:s", "2025-06-03T08:09:01") == "2025-6-3 8:9:1"
    """
    时间 = 创建日期时间(timestr)
    return format.translate(
        str.maketrans(
            {
                "Y": str(时间.取年()),
                "m": str(时间.取月()),
                "d": str(时间.取日()),
                "H": str(时间.取小时()),
                "i": str(时间.取分钟()),
                "s": str(时间.取秒()),
            }
        )
    )
