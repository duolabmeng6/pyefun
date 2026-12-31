"""固定样例不需要 Pendulum，安装时间扩展时另与旧格式逐项比较。"""

from datetime import UTC, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from pyefun.核心支持库._时间格式 import _数字排版, _格式化
from pyefun.核心支持库.日期时间操作 import 日期时间


def test_闰日与微秒不舍入():
    时间 = datetime(2024, 2, 29, 13, 2, 3, 45009)
    assert _格式化(时间, "YYYY-MM-DD HH:mm:ss", "zh") == "2024-02-29 13:02:03"
    assert _格式化(时间, "YYYY-MM-DD", "en") == "2024-02-29"
    assert _格式化(时间, "HH:mm:ss", "zh") == "13:02:03"
    assert _格式化(时间, "Y年M月D日 第Q季 DDD DDDD", "zh") == "2024年2月29日 第1季 60 060"
    assert _格式化(时间, "YY/M/D h:mm:ss A", "en") == "24/2/29 1:02:03 PM"
    assert _格式化(时间, "S SS SSS SSSS SSSSS SSSSSS", "zh") == "0 04 045 0450 04500 045009"


def test_中英文星期与序数():
    周日 = datetime(2021, 1, 3)
    模板 = "Q Qo MMM MMMM Do DDDo d do dd ddd dddd e eo E wo"
    assert _格式化(周日, 模板, "zh") == "1 1 1月 一月 3 3 0 0 周日 周日 星期日 6 7 7 53"
    assert _格式化(周日, 模板, "en") == "1 1st Jan January 3rd 3rd 0 0th Su Sun Sunday 0 1st 7 53rd"
    for 日, 后缀 in [(11, "th"), (12, "th"), (13, "th"), (21, "st"), (22, "nd"), (23, "rd")]:
        assert _格式化(datetime(2024, 1, 日), "Do", "en") == f"{日}{后缀}"


def test_本地格式与午夜正午():
    午夜 = datetime(2024, 6, 7, 0, 9, 5)
    assert _格式化(午夜, "L LT LTS", "zh") == "2024-06-07 上午12点09分 上午12点9分5秒"
    assert _格式化(午夜, "LLLL", "zh") == "2024年6月7日星期五上午12点09分"
    assert _格式化(午夜, "L LT LTS", "en") == "06/07/2024 12:09 AM 12:09:05 AM"
    正午 = 午夜.replace(hour=12)
    assert _格式化(正午, "LLLL", "en") == "Friday, June 7, 2024 12:09 PM"
    assert _格式化(正午, "HH:mm A hh:m:s", "zh") == "12:09 下午 12:9:5"


def test_转义仅处理一次并保留不支持的标记():
    时间 = datetime(2024, 1, 1)
    assert _格式化(时间, "", "en") == ""
    assert _格式化(时间, r"[YYYY] YYYY \M \D \[X\]", "zh") == "YYYY 2024 M D [1704067200]"
    assert _格式化(时间, r"[[D]] [LT] [] \\A", "en") == r"[D] LT  \AM"
    assert _格式化(时间, "a EEEE W ww SSSSSSS", "zh") == "a EEEE W ww SSSSSSS"
    assert _格式化(时间, "YYYYMMDD[T]HHmmss[Z]", "zh") == "20240101T000000Z"


def test_夏令时结束时同一模板区分两次一点半():
    订单 = datetime(2024, 11, 3, 1, 30, tzinfo=ZoneInfo("America/New_York"))
    模板 = "HH:mm Z X"
    assert _格式化(订单, 模板, "zh") == "01:30 -04:00 1730611800"
    assert _格式化(订单.replace(fold=1), 模板, "zh") == "01:30 -05:00 1730615400"


def test_无时区按UTC计算负时间戳():
    时间 = datetime(1969, 12, 31, 23, 59, 59, 123456)
    assert _格式化(时间, "X", "en") == "-1"
    assert _格式化(时间, "x", "zh") == "-877"
    模板 = "X x z zz Z ZZ"
    for 时区 in (None, UTC):
        assert _格式化(时间.replace(tzinfo=时区), 模板, "zh") == "-1 -877 UTC UTC +00:00 +0000"
    assert _格式化(datetime.max, "X x", "en") == "253402300799 253402300799999"
    assert _格式化(datetime.min, "X x", "en") == "-62135596800 -62135596800000"


@pytest.mark.parametrize(
    ("时区", "结果"),
    [
        (timezone(timedelta(0), "+00:00"), "+00:00 +00:00 +00:00 +0000 0"),
        (timezone(timedelta(hours=5, minutes=45)), "+05:45 +05:45 +05:45 +0545 -20700"),
        (timezone(timedelta(minutes=-30)), "-00:30 -00:30 -00:30 -0030 1800"),
        (ZoneInfo("Asia/Shanghai"), "Asia/Shanghai CST +08:00 +0800 -28800"),
    ],
)
def test_固定偏移和具名时区(时区, 结果):
    assert _格式化(datetime(1970, 1, 1, tzinfo=时区), "z zz Z ZZ X", "en") == 结果


def test_夏令时结束时同一钟面有两种偏移():
    时间 = datetime(2024, 11, 3, 1, 30, tzinfo=ZoneInfo("America/New_York"))
    assert _格式化(时间, "zz Z X", "zh") == "EDT -04:00 1730611800"
    assert _格式化(时间.replace(fold=1), "zz Z X", "zh") == "EST -05:00 1730615400"


def test_与可选的旧版格式逐项对照():
    旧库 = pytest.importorskip("pendulum")
    模板 = (
        "Y YY YYYY Q Qo M MM MMM MMMM Mo D DD DDD DDDD Do DDDo d do dd ddd dddd e eo E wo "
        "H HH h hh m mm s ss A S SS SSS SSSS SSSSS SSSSSS z zz Z ZZ X x LT LTS L LL LLL LLLL "
        r"[YYYY-MM-DD] \H YYYYMMDD[T]HHmmss.SSS[Z]"
    )
    for 月 in range(1, 13):
        字段 = (1969 if 月 % 2 else 2024, 月, 10 + 月, 月 * 2 - 1, 月, 0, 31415 * 月)
        for 区, 时区 in [
            ("UTC", UTC),
            ("Asia/Shanghai", ZoneInfo("Asia/Shanghai")),
            (-3.5, timezone(timedelta(hours=-3.5))),
        ]:
            参考 = 旧库.datetime(*字段, tz=区)
            时间 = datetime(*字段, tzinfo=时区)
            for 语言 in ("en", "zh"):
                assert _格式化(时间, 模板, 语言) == 参考.format(模板, locale=语言)


def test_数字模板不计算星期且连续调用不复用时刻():
    class 计时时刻(datetime):
        def weekday(self):
            pytest.fail("数字日期不需要计算星期")

    模板 = "YYYY年MM月DD日 H:m:s hh:mm:ss"
    首日 = 计时时刻(1, 1, 1)
    闰日 = 计时时刻(2024, 2, 29, 13, 2, 3)
    assert _格式化(首日, 模板, "zh") == "1年01月01日 0:0:0 12:00:00"
    assert _格式化(闰日, 模板, "en") == "2024年02月29日 13:2:3 01:02:03"
    assert _格式化(闰日, "LL", "zh") == "2024年2月29日"
    assert _格式化(首日, "L", "en") == "01/01/1"
    日志 = "[出库] YYYY-MM-DD[T]HH:mm:ss.SSS[Z]"
    assert _格式化(首日, 日志, "en") == "出库 1-01-01T00:00:00.000Z"
    assert _格式化(闰日.replace(microsecond=999999), 日志, "zh") == "出库 2024-02-29T13:02:03.999Z"
    assert _格式化(闰日.replace(microsecond=78), r"\M M/DD h:mm:ss.SSSSSS", "zh") == (
        "M 2/29 1:02:03.000078"
    )


def test_时差和订单编号无需计算星期和年内日():
    class 订单时间(datetime):
        def weekday(self):
            pytest.fail("订单字段没有星期")

        def toordinal(self):
            pytest.fail("订单字段没有年内日")

    模板 = "[{1:0>2}] YY-MM-DD[T]HH:mm:ss.SSSZ ZZ"
    东区 = 订单时间(2024, 2, 29, 1, 2, 3, 4005, timezone(timedelta(hours=5, minutes=45)))
    西区 = 东区.replace(year=424, tzinfo=timezone(timedelta(hours=-3, minutes=-30)))
    assert _格式化(东区, 模板, "zh") == "{1:0>2} 24-02-29T01:02:03.004+05:45 +0545"
    assert _格式化(西区, 模板, "en") == "{1:0>2} 4-02-29T01:02:03.004-03:30 -0330"


def test_补零模板覆盖全部分秒且不改变年份和十二小时制():
    for 分 in range(60):
        时, 秒 = 分 % 24, 59 - 分
        时间 = datetime(7, 2, 3, 时, 分, 秒)
        时分秒 = f"{时:02}:{分:02}:{秒:02}"
        assert _格式化(时间, "YYYY-MM-DD HH:mm:ss", "zh") == "7-02-03 " + 时分秒
        assert _格式化(时间, "HH:mm:ss", "en") == 时分秒
        assert _格式化(时间, "YYYY年MM月DD日 HH:mm:ss hh", "zh") == (
            f"7年02月03日 {时分秒} {时 % 12 or 12:02}"
        )
        assert _格式化(时间, "M/DD h:mm:ss", "en") == f"2/03 {时 % 12 or 12}:{分:02}:{秒:02}"


def test_模板中的大括号和方括号按原规则处理():
    时间 = datetime(2024, 2, 29)
    assert _格式化(时间, "{0} {YYYY} % [M] {{D}}", "zh") == "{0} {2024} % M {{29}}"
    assert _格式化(时间, "[备注:0>2}] MM:DD", "zh") == "备注:0>2} 02:29"
    assert _格式化(时间, r"\Y[YY] {0:02} Y/M/D", "en") == "YYY {0:02} 2024/2/29"
    assert _格式化(时间, "YYYY" * 300, "en") == "2024" * 300


@pytest.mark.parametrize("语言", ["en", "zh", "fr"])
def test_选装时间库的数字模板与本地化标记(语言):
    旧库 = pytest.importorskip("pendulum")
    原语言 = 旧库.get_locale()
    try:
        旧库.set_locale(语言)
        for 文本 in [
            "0001-01-01",
            "2024-02-29T13:02:03+05:45",
            "2024-02-29T13:02:03.004578+05:45",
            "9999-12-31T23:59:59Z",
        ]:
            时间 = 日期时间(文本)
            原值 = 时间.datetime()
            assert type(原值) is 旧库.DateTime
            for 模板 in (
                "YYYY-MM-DD HH:mm:ss",
                "YYYY年MM月DD日 HH时mm分ss秒",
                "Y/M/D h:mm:ss hh H:m:s",
                "YYYYMMDDHHmmss",
                "YYYY-MM-DD[T]HH:mm:ss.SSS[Z]",
                "[BK-001] YY-MM-DD[T]HH:mm:ss.SSSZ ZZ",
                "S SS SSS SSSS SSSSS SSSSSS SSSSSSS",
                r"[出库] Y/M/D \H hh:mm:ss.SSSSSS",
                "YY MMM MMMM DDD DDDD",
                "LLLL dddd a A k kk ZZ",
                r"Y [MM] \D {HH}",
                "YYYY" * 65,
            ):
                assert 时间.到文本(模板) == 原值.format(模板)
            assert 时间.datetime() is 原值
    finally:
        旧库.set_locale(原语言)


def test_选装时间库的订单模板只复用规则相同的标记():
    时间 = datetime(2024, 2, 29, tzinfo=timezone(timedelta(hours=-3, minutes=-30)))
    模板 = "[BK-001] YY-MM-DD[T]HH:mm:ss.SSSZ ZZ"
    assert _数字排版(时间, 模板) == "BK-001 24-02-29T00:00:00.000-03:30 -0330"
    # Pendulum 对无时区日期输出空偏移，本地格式则按 UTC 处理。
    assert _数字排版(时间.replace(tzinfo=None), 模板) is None
    for 标记 in ("a", "k", "W", "GGGG", "MMM", "DDD", "SSSSSSS", "LLLL"):
        assert _数字排版(时间, 模板 + " " + 标记) is None


def test_选装时间库的自定义排版仍然生效(monkeypatch):
    from types import SimpleNamespace

    旧库 = pytest.importorskip("pendulum")
    时间 = 日期时间("2024-01-01")
    自定义 = SimpleNamespace(format=lambda dt, fmt, locale: "实例" + fmt)
    monkeypatch.setattr(时间.datetime(), "_formatter", 自定义)
    assert 时间.到文本("YYYY-MM") == "实例YYYY-MM"
    时间 = 日期时间("2024-01-01")
    monkeypatch.setattr(旧库.DateTime, "format", lambda self, fmt: "自定义" + fmt)
    assert 时间.到文本("YYYY-MM") == "自定义YYYY-MM"
