"""检查时区、闰年以及旧版格式和区间遍历。"""

import time

import pytest

from pyefun.核心支持库.日期时间操作 import (
    date,
    now,
    创建日期时间,
    取现行时间,
    取现行时间2,
    取现行时间戳,
    日期到时间戳,
    日期时间,
    时间_设置语言包,
    时间迭代,
)


def test_读取闰日各字段():
    t = 创建日期时间("2024-02-29 13:14:15.123456")
    assert str(t) == "2024-02-29 13:14:15"
    assert t.到文本("YYYY年MM月DD日 HH时mm分ss秒") == "2024年02月29日 13时14分15秒"
    assert t.取日期() == "2024-02-29"
    assert (t.取年(), t.取月(), t.取日()) == (2024, 2, 29)
    assert (t.取小时(), t.取分钟(), t.取秒()) == (13, 14, 15)
    assert t.取微秒() == t.取微妙() == 123456
    assert t.取每周的第几天() == 4
    assert 日期时间("2024-03-03").取每周的第几天() == 0
    assert t.取每年的第几天() == 60
    assert t.取每月的第几周() == 5
    assert t.取每年的第几周() == 9
    assert t.取月天数() == 29


def test_修改副本和月末进位():
    原时间 = 日期时间("2024-01-31 23:59:59.9")
    t = 原时间.copy()
    assert t.增减日期时间(months=1) is t
    assert t.取日期() == "2024-02-29"
    assert t.设置年月日(day=28) is t
    assert t.设置时分秒(1, 2, 3) is t
    assert t.取微秒() == 0
    assert t.到文本() == "2024-02-28 01:02:03"
    t.增减日期时间(years=1, months=1, weeks=-1, days=1, hours=1, minutes=2, seconds=-1)
    assert str(t) == "2025-03-22 02:04:02"
    assert str(原时间) == "2024-01-31 23:59:59"
    with pytest.raises(ValueError):
        原时间.设置年月日(month=2)
    assert 原时间.取月() == 1


def test_正负间隔分别统计各单位的总数():
    t = 日期时间("2024-02-29")
    目标 = 日期时间("2024-03-08 01:01:01")
    间隔 = {
        "years": 0,
        "months": 0,
        "days": 8,
        "hours": 193,
        "minutes": 11581,
        "seconds": 694861,
        "weeks": 1,
    }
    assert t.取时间间隔(目标.datetime()) == 间隔
    assert 目标.取时间间隔(t) == {单位: -数值 for 单位, 数值 in 间隔.items()}
    一年 = 日期时间("2024-12-31").取时间间隔(日期时间("2025-12-31"))
    assert (一年["months"], 一年["years"]) == (12, 1)


def test_时间戳和时区约定():
    assert 日期到时间戳("1970-01-01") == 0
    assert 日期到时间戳("1970-01-01T08:00:00+08:00") == 0
    assert 日期时间(0).到文本() == "1970-01-01 08:00:00"
    assert 创建日期时间(-1).取时间戳() == -1
    assert date("Y-m-d H:i:s", 0) == "1970-1-1 8:0:0"


def test_现行时间和别名():
    起点 = int(time.time())
    时间戳 = [取现行时间戳(), 日期到时间戳(), now().取时间戳(), 取现行时间().取时间戳()]
    终点 = int(time.time())
    assert all(起点 <= 数值 <= 终点 for 数值 in 时间戳)
    assert now().datetime().timezone_name == "UTC"


def test_现行本地格式(monkeypatch):
    指定时刻 = time.struct_time((2024, 1, 2, 3, 4, 5, 1, 2, -1))
    monkeypatch.setattr(time, "localtime", lambda: 指定时刻)
    原格式化 = time.strftime

    def 仅支持ASCII(模板, 时间):
        assert 模板.isascii()
        return 原格式化(模板, 时间)

    monkeypatch.setattr(time, "strftime", 仅支持ASCII)
    assert (
        取现行时间2("今天是%Y年%m月%d日，完成度100%%", True) == "今天是2024年01月02日，完成度100%"
    )
    assert 取现行时间2(1) == "2024-01-02 03:04:05"
    assert 取现行时间2(2) == "2024-01-02"
    assert 取现行时间2(3) == "03:04:05"
    assert 取现行时间2(4) == "2024年01月02日03时04分05秒"
    assert 取现行时间2("%d %H:%M:%S", True) == "02 03:04:05"
    assert 取现行时间2(5) is None
    with pytest.raises(TypeError):
        取现行时间2(1, 自定义=True)


def test_语言包和相对时间():
    from pyefun.核心支持库.日期时间操作 import _兼容库

    pendulum = _兼容库()
    原语言 = pendulum.get_locale() if pendulum else "en"
    try:
        时间_设置语言包()
        assert "前" in 取现行时间().增减日期时间(days=-3).取友好时间()
        时间_设置语言包("en")
        with pytest.raises(ValueError):
            时间_设置语言包("zz")
        assert 日期时间("2024-02-29").到文本("dddd") == "Thursday"
        assert "ago" in 取现行时间().增减日期时间(days=-3).取友好时间()
    finally:
        时间_设置语言包(原语言)


def test_按月和按天迭代():
    区间 = 时间迭代("2024-01-17", "2024-05-16")
    assert [t.month for t in 区间.range("months")] == [1, 2, 3, 4]
    跨月 = 时间迭代("2024-02-28", "2024-03-01")
    assert [t.to_date_string() for t in 跨月.range("days")] == [
        "2024-02-28",
        "2024-02-29",
        "2024-03-01",
    ]


@pytest.mark.parametrize("文本", ["", "非日期", "2023-02-29", "P3D"])
def test_无效日期和非日期对象(文本):
    with pytest.raises(ValueError):
        日期时间(文本)


def test_中文预设一次排版年月日和时分秒(monkeypatch):
    调用 = []
    原格式化 = time.strftime
    闰日 = time.struct_time((2024, 2, 29, 0, 5, 7, 3, 60, -1))

    def 记录格式(格式, 时刻):
        调用.append(格式)
        return 原格式化(格式, 时刻)

    monkeypatch.setattr(time, "localtime", lambda: 闰日)
    monkeypatch.setattr(time, "strftime", 记录格式)
    assert 取现行时间2(4) == "2024年02月29日00时05分07秒"
    assert len(调用) == 1 and 调用[0].isascii()


@pytest.mark.parametrize("小数", ["", ".1", ".012", ".000001", ".999999"])
def test_时间戳对含小数与不同时区的纪元边界一致(小数):
    for 偏移 in ("", "Z", "+00:00", "-00:00"):
        assert 日期到时间戳(f"1969-12-31T23:59:59{小数}{偏移}") == -1
        assert 日期到时间戳(f"1970-01-01 00:00:00{小数}{偏移}") == 0
    assert 日期到时间戳(f"1970-01-01T08:00:00{小数}+08:00") == 0
    assert 日期到时间戳(f"1969-12-31 23:30:00{小数}-00:30") == 0
