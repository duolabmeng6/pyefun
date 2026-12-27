"""日期解析无需第三方库，额外安装 Pendulum 时也与原接口对照。"""

from datetime import date, datetime, time, timezone

import pytest

from pyefun.核心支持库._日期解析 import _解析

_样本 = [
    ("2024-W00-1", "2023-12-25T00:00:00+00:00", "UTC"),
    ("2024-W01-0", "2023-12-31T00:00:00+00:00", "UTC"),
    ("2024-01-01T10:00:00+01:60", "2024-01-01T10:00:00+02:00", "+02:00"),
    ("0001-01-01", "0001-01-01T00:00:00+00:00", "UTC"),
    ("2024", "2024-01-01T00:00:00+00:00", "UTC"),
    ("2024-02", "2024-02-01T00:00:00+00:00", "UTC"),
    ("2024/02/29 3:4:5", "2024-02-29T03:04:05+00:00", "UTC"),
    ("2024:03:20", "2024-03-20T00:00:00+00:00", "UTC"),
    ("20240229T131415Z", "2024-02-29T13:14:15+00:00", "UTC"),
    ("2024-02-29 13:14:15,123456789", "2024-02-29T13:14:15.123456+00:00", "UTC"),
    ("2024-03-21T00:00:00+00:00", "2024-03-21T00:00:00+00:00", "+00:00"),
    ("2024-03-21T00:00-0000", "2024-03-21T00:00:00+00:00", "+00:00"),
    ("2024-03-21T00:00:00.7-00:30", "2024-03-21T00:00:00.700000-00:30", "-00:30"),
    ("2024-03-21T16:03+08", "2024-03-21T16:03:00+08:00", "+08:00"),
    ("2020-W53-7T23:59:59+0545", "2021-01-03T23:59:59+05:45", "+05:45"),
    ("2020W01", "2019-12-30T00:00:00+00:00", "UTC"),
    ("2024-060T12:34:56Z", "2024-02-29T12:34:56+00:00", "UTC"),
    ("2024366", "2024-12-31T00:00:00+00:00", "UTC"),
    ("9999-365", "9999-12-31T00:00:00+00:00", "UTC"),
]


@pytest.mark.parametrize("文本,标准结果,时区名", _样本)
def test_日期与偏移不受本地时区影响(文本, 标准结果, 时区名):
    结果 = _解析(文本)
    assert type(结果) is datetime
    assert (结果.isoformat(), 结果.tzname()) == (标准结果, 时区名)
    if 时区名 == "UTC":
        assert 结果.tzinfo is timezone.utc


@pytest.mark.parametrize("文本,标准结果,时区名", _样本)
def test_公开入口的完整日期与补全日期都使用原规则(monkeypatch, 文本, 标准结果, 时区名):
    from pyefun import 创建日期时间, 日期到时间戳
    from pyefun.核心支持库 import 日期时间操作

    monkeypatch.setattr(日期时间操作, "_兼容库", lambda: None)
    日期 = 创建日期时间(文本)
    结果 = 日期.datetime()
    assert (结果.isoformat(), 结果.tzname()) == (标准结果, 时区名)
    经过 = datetime.fromisoformat(标准结果) - datetime(1970, 1, 1, tzinfo=timezone.utc)
    assert 日期到时间戳(文本) == 日期.取时间戳() == 经过.days * 86400 + 经过.seconds


def test_now返回当前UTC时刻():
    起点 = datetime.now(timezone.utc)
    结果 = _解析("now")
    assert 结果.tzinfo is timezone.utc
    assert 起点 <= 结果 <= datetime.now(timezone.utc)


@pytest.mark.parametrize(
    "文本,时刻",
    [
        ("1:2", time(1, 2)),
        ("T235959", time(23, 59, 59)),
        ("12:34:56.7+08:00", time(12, 34, 56, 700000)),
    ],
)
def test_仅时刻用本地今天和UTC时区(文本, 时刻):
    今天 = date.today()
    结果 = _解析(文本)
    assert 结果.date() in (今天, date.today())
    assert 结果.time() == 时刻 and 结果.tzinfo is timezone.utc


@pytest.mark.parametrize(
    "文本",
    [
        "",
        "非日期",
        "2023-02-29",
        "2023-366",
        "2024-000",
        "2024-W53-1",
        "2024-W01-8",
        "24:00",
        "2024-02-29T24:00:00Z",
        "20240101T240000",
        "2024-01-01X12:00",
        "2024-01-01 10:00:00+24:00",
        "P1D",
        "PT12H",
        "2024-01-01/2024-01-02",
        "P1D/2024-01-02",
    ],
)
def test_拒绝非法日期时长和区间(文本):
    with pytest.raises(ValueError):
        _解析(文本)


def test_与旧版日期解析器对照():
    from importlib.metadata import version

    from pyefun import 创建日期时间

    pendulum = pytest.importorskip("pendulum")
    # 3.0、3.1 的原生扩展拒绝下列周日期和年内日，纯 Python 版本能解析。
    # 公开入口应跟随实际安装的解析器，内置实现的固定期望另有逐项测试。
    早期差异 = {"2024-W01-0", "2024-060T12:34:56Z", "2024366", "9999-365"}
    for 文本, _, _ in _样本:
        try:
            旧 = pendulum.parse(文本)
        except ValueError as 错误:
            if 文本 not in 早期差异 or not version("pendulum").startswith(("3.0.", "3.1.")):
                raise
            with pytest.raises(type(错误)) as 实际:
                创建日期时间(文本)
            assert 实际.value.args == 错误.args
            continue
        新 = _解析(文本)
        assert (新.isoformat(), 新.tzname()) == (旧.isoformat(), 旧.tzname()), 文本
        公开 = 创建日期时间(文本).datetime()
        assert (公开.isoformat(), 公开.tzname()) == (旧.isoformat(), 旧.tzname()), 文本


def test_选装时间库保留原生对象和时区细节():
    from pyefun import 创建日期时间

    旧库 = pytest.importorskip("pendulum")
    for 文本 in (
        "0001-01-01",
        "2024-02-29 12:34:56",
        "1969-12-31T23:59:59.9Z",
        "9999-12-31T23:59:59.999999Z",
        "2024-11-03T01:30:00-04:00",
        "2024-02-29T00:00:00-00:00",
        "2024-02-29T00:00:00+00:00",
        "2024-02-29T00:00:00.1234567Z",
    ):
        期望 = 旧库.parse(文本)
        实际 = 创建日期时间(文本).datetime()
        assert type(实际) is type(期望) is 旧库.DateTime
        assert type(实际.tzinfo) is type(期望.tzinfo)
        assert 实际.isoformat() == 期望.isoformat()
        assert 实际.fold == 期望.fold
        assert 实际.tzname() == 期望.tzname()
        assert 实际.int_timestamp == 期望.int_timestamp
        if 期望.tzinfo is 旧库.UTC:
            assert 实际.tzinfo is 旧库.UTC
    for 文本 in ("2023-02-29", "2024-13-01 12:34:56", "0000-01-01"):
        with pytest.raises(ValueError) as 旧错误:
            旧库.parse(文本)
        with pytest.raises(type(旧错误.value)) as 新错误:
            创建日期时间(文本)
        assert 新错误.value.args == 旧错误.value.args


def test_自定义日期解析仍能接管完整日期(monkeypatch):
    from functools import wraps

    from pyefun import 创建日期时间

    旧库 = pytest.importorskip("pendulum")
    指定 = 旧库.datetime(2020, 3, 4, tz="Asia/Shanghai")

    @wraps(旧库.parse)
    def 按配置解析(文本):
        return 指定

    monkeypatch.setattr(旧库, "parse", 按配置解析)
    assert 创建日期时间("2024-01-01").datetime() is 指定


def test_选装时间库替换日期类型时继续调用原工厂(monkeypatch):
    from pyefun import 创建日期时间

    旧库 = pytest.importorskip("pendulum")

    class 自定义时刻(旧库.DateTime):
        @classmethod
        def create(cls, *args, **kwargs):
            return cls(2020, 3, 4)

    monkeypatch.setattr(旧库, "DateTime", 自定义时刻)
    assert 创建日期时间("2024-01-01").取日期() == "2020-03-04"


@pytest.mark.parametrize(
    "文本,时区名",
    [
        ("0001-01-01", "UTC"),
        ("2024-02-29 01:23:45", "UTC"),
        ("1969-12-31T23:59:59.999999Z", "UTC"),
        ("2024-02-29T00:00:00-00:00", "+00:00"),
        ("2024-02-29T00:00:00.7+00:00", "+00:00"),
        ("2024-03-21 12:30:00-00:30", "-00:30"),
        ("9999-12-31T23:59:59+23:59", "+23:59"),
    ],
)
def test_完整日期直接构造内置时刻并保留偏移名(monkeypatch, 文本, 时区名):
    from pyefun.核心支持库 import _日期解析
    from pyefun.核心支持库._日历 import _时刻

    def 不需要补全(日期):
        pytest.fail(f"完整日期无需再拆分补全 {日期}")

    monkeypatch.setattr(_日期解析, "_补全日期", 不需要补全)
    结果 = _时刻.创建(文本)
    预期 = datetime.fromisoformat(文本)
    if 预期.tzinfo is None:
        预期 = 预期.replace(tzinfo=timezone.utc)
    assert type(结果) is _时刻
    assert (结果.isoformat(), 结果.timezone_name) == (预期.isoformat(), 时区名)
    assert (结果.tzinfo is timezone.utc) == (时区名 == "UTC")
