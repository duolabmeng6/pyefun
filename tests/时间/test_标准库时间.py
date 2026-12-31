"""无 Pendulum 的公开路径、时区边界以及已安装可选依赖时的差分对照。"""

from datetime import datetime
from unittest.mock import patch
from weakref import ref

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from pyefun.核心支持库 import 日期时间操作 as 日期
from pyefun.核心支持库._日历 import _区间, _时刻


def test_无可选库时所有入口使用标准库():
    with patch.object(日期, "_兼容库", return_value=None):
        assert isinstance(日期.now().datetime(), datetime)
        本地 = 日期.日期时间(0).datetime()
        assert 本地.timezone_name == "Asia/Shanghai"
        assert 本地.to_datetime_string() == "1970-01-01 08:00:00"
        assert 本地.on(2024, 2, 29).to_date_string() == "2024-02-29"
        assert 日期.取现行时间().datetime().timezone_name == "UTC"
        时间 = 日期.创建日期时间("2024-02-29T12:34:56.123456+08:00")
        assert 时间.datetime().timezone_name == "+08:00"
        assert 时间.取微妙() == 时间.取微秒() == 123456
        assert 时间.取时间戳() == 日期.日期到时间戳("2024-02-29T04:34:56Z")
        assert 时间.取时间间隔(时间.copy().增减日期时间(days=-7))["weeks"] == -1
        assert 日期.date("Y-m-d H:i:s", 0) == "1970-1-1 8:0:0"
        try:
            日期.时间_设置语言包("zh")
            assert "前" in 日期.now().增减日期时间(days=-2).取友好时间()
            with pytest.raises(ValueError):
                日期.时间_设置语言包("zz")
        finally:
            日期.时间_设置语言包("en")


def test_上海夏令时区分日历日与实际经过时间():
    with patch.object(日期, "_兼容库", return_value=None):
        起点 = 日期.日期时间(671563800)
        assert str(起点) == "1991-04-14 01:30:00"
        assert str(起点.copy().增减日期时间(days=1)) == "1991-04-15 01:30:00"
        assert str(起点.copy().增减日期时间(hours=24)) == "1991-04-15 02:30:00"
        assert 起点.设置时分秒(2, 30).取时间戳() == 671567400
        前, 后 = 日期.日期时间(684865800), 日期.日期时间(684869400)
        assert str(前) == str(后) == "1991-09-15 01:30:00"
        assert 后.取时间戳() - 前.取时间戳() == 3600
        assert 前.增减日期时间(hours=1).取时间戳() == 后.取时间戳()


def test_迭代从最初日期偏移且保留末日():
    with patch.object(日期, "_兼容库", return_value=None):
        区间 = 日期.时间迭代("2024-01-31", "2024-05-30")
        assert [x.day for x in 区间.range("months")] == [31, 29, 31, 30]
        反向 = 日期.时间迭代("2024-03-02", "2024-02-27")
        assert [x.day for x in 反向.range("days", 2)] == [2, 29, 27]
        assert 反向.in_days() == -4
        assert 反向.in_seconds() == 反向.total_seconds() == -4 * 86400
        assert 反向.in_minutes() == 60 * 反向.in_hours() == -4 * 24 * 60
        assert 反向.in_months() == 反向.in_years() == 反向.in_weeks() == 0
        assert 反向.start.subtract(days=4) == 反向.end
        assert 反向.end.in_timezone("UTC").to_iso8601_string() == "2024-02-27T00:00:00Z"
        assert [x.day for x in 日期.时间迭代("2024-01-01", "2024-01-01")] == [1]
        with pytest.raises(ValueError):
            next(区间.range("days", 0))


@given(st.integers(-62_135_596_800, 253_402_271_999))
@example(-62_135_596_800)
@example(253_402_271_999)
@example(684865800)
@example(684869400)
def test_标准库上海时间往返(秒):
    assert _时刻.创建(秒).int_timestamp == 秒


def test_选装时间库保留上海时区及回拨前后的两个时刻():
    库 = pytest.importorskip("pendulum")
    原点 = 库.datetime(1970, 1, 1, tz="UTC")
    for 秒 in (-62_135_596_800, -2_208_988_800, -1, 0, 684865800, 684869400, 253_402_271_999):
        原值 = 原点.add(seconds=秒).in_timezone("Asia/Shanghai")
        结果 = 日期.创建日期时间(timestr=秒).datetime()
        assert type(结果) is 库.DateTime
        assert 结果.isoformat() == 原值.isoformat()
        assert 结果.fold == 原值.fold
        assert 结果.timezone_name == 原值.timezone_name
        assert 结果.int_timestamp == 原值.int_timestamp == 秒
    for 越界秒 in (-62_135_596_801, 253_402_272_000, 2**90):
        with pytest.raises(OverflowError) as 原错误:
            原点.add(seconds=越界秒).in_timezone("Asia/Shanghai")
        with pytest.raises(OverflowError) as 错误:
            日期.创建日期时间(越界秒)
        assert 错误.value.args == 原错误.value.args


def test_逐单换算复用上海时区并尊重选装库清理缓存():
    库 = pytest.importorskip("pendulum")
    时区类 = type(库.timezone("Asia/Shanghai"))
    时区类.clear_cache(only_keys=["Asia/Shanghai"])
    # 逐行导出文本后不保留前一笔订单的日期对象。
    首次 = ref(日期.日期时间(0).datetime().tzinfo)
    当前 = 日期.日期时间(1).datetime().tzinfo
    assert 首次() is 当前
    时区类.clear_cache(only_keys=["Asia/Shanghai"])
    更新 = 日期.日期时间(2).datetime().tzinfo
    assert 更新 is not 当前
    assert 更新 is 库.timezone("Asia/Shanghai")


def test_选装时间库保留自定义加秒行为(monkeypatch):
    库 = pytest.importorskip("pendulum")
    原加法 = 库.DateTime.add

    def 加秒(self, *, seconds):
        return 原加法(self, seconds=seconds + 1)

    monkeypatch.setattr(库.DateTime, "add", 加秒)
    assert 日期.创建日期时间(10).取时间戳() == 11


@given(
    st.integers(-2_208_988_800, 4_102_444_800),
    st.integers(-36, 36),
    st.integers(-45, 45),
    st.integers(-48, 48),
)
@example(671563800, 0, 1, 0)
@example(684869400, 0, 0, -1)
def test_跨月跨时区运算与可选库一致(秒, 月, 日, 时):
    p = pytest.importorskip("pendulum")
    原版 = p.datetime(1970, 1, 1, tz="UTC").add(seconds=秒).in_timezone("Asia/Shanghai")
    旧 = 原版.add(months=月, days=日, hours=时)
    新 = _时刻.创建(秒).add(months=月, days=日, hours=时)
    assert 新.isoformat() == 旧.isoformat()
    assert 新.int_timestamp == 旧.int_timestamp
    assert (新.day_of_year, 新.week_of_month, 新.week_of_year, 新.days_in_month) == (
        旧.day_of_year,
        旧.week_of_month,
        旧.week_of_year,
        旧.days_in_month,
    )


def test_原环境仍返回原生库对象():
    p = pytest.importorskip("pendulum")
    assert isinstance(日期.日期时间(0).datetime(), p.DateTime)
    assert isinstance(日期.时间迭代("2000", "2001"), p.Interval)


@given(st.integers(1, 28), st.integers(1, 6), st.sampled_from(["days", "weeks", "months", "years"]))
def test_相同步长下正反区间与可选库一致(日, 步长, 单位):
    p = pytest.importorskip("pendulum")
    a, b = f"2023-12-{日:02}", f"2024-05-{日:02}"
    for 起, 止 in [(a, b), (b, a)]:
        内置 = _区间(_时刻.创建(起), _时刻.创建(止))
        旧 = p.interval(p.parse(起), p.parse(止))
        assert [d.isoformat() for d in 内置.range(单位, 步长)] == [
            d.isoformat() for d in 旧.range(单位, 步长)
        ]


def test_仅在兼容库本身缺失时允许回退():
    for 名称 in ["pendulum", "内部缺失依赖"]:
        缺失 = ModuleNotFoundError(name=名称)
        with patch.object(日期, "import_module", side_effect=缺失):
            if 名称 == "pendulum":
                assert 日期._兼容库.__wrapped__() is None
            else:
                with pytest.raises(ModuleNotFoundError) as 错误:
                    日期._兼容库.__wrapped__()
                assert 错误.value is 缺失


@given(st.datetimes(), st.integers(-1439, 1439), st.sampled_from([" ", "T"]))
@example(datetime(1969, 12, 31, 23, 59, 59, 999999), 0, "T")
@example(datetime(1, 1, 1), 330, "T")
@example(datetime(9999, 12, 31, 23, 59, 59), -420, " ")
def test_标准时间文本按分钟偏移精确取整(时间, 分钟, 分隔):
    from datetime import UTC, timedelta, timezone

    时刻 = 时间.replace(tzinfo=timezone(timedelta(minutes=分钟)))
    文本 = 时刻.isoformat(分隔)
    期望 = (时刻 - datetime(1970, 1, 1, tzinfo=UTC)) // timedelta(seconds=1)
    assert (
        日期.日期到时间戳(文本)
        == _时刻.创建(文本).int_timestamp
        == 日期.日期时间(文本).取时间戳()
        == 期望
    )
    if 分钟 == 0:
        assert 日期.日期到时间戳(文本[:-6] + "Z") == 期望


@given(st.dates(), st.integers(-3600, 3600))
@example(datetime(2023, 1, 31).date(), 1)
@example(datetime(2024, 2, 29).date(), -12)
def test_整月移动只在月末截短时丢失日期(日期值, 偏移):
    from calendar import monthrange
    from datetime import UTC

    目标年, 零基月 = divmod(12 * 日期值.year + 日期值.month - 1 + 偏移, 12)
    if not 1 <= 目标年 <= 9999:
        return
    原值 = _时刻(日期值.year, 日期值.month, 日期值.day, tzinfo=UTC)
    目标月长 = monthrange(目标年, 零基月 + 1)[1]
    结果 = 原值.add(months=偏移)
    assert (结果.year, 结果.month, 结果.day) == (目标年, 零基月 + 1, min(原值.day, 目标月长))
    assert (结果.subtract(months=偏移) == 原值) == (原值.day <= 目标月长)


@pytest.mark.parametrize("内置", [True, False])
def test_两个后端只接受正步长且倒序交换端点(内置):
    from itertools import islice

    依赖 = None if 内置 else pytest.importorskip("pendulum")
    with patch.object(日期, "_兼容库", return_value=依赖):
        正序 = 日期.时间迭代("2024-02-28", "2024-03-01")
        倒序 = 日期.时间迭代("2024-03-01", "2024-02-28")
        for 区间 in (正序, 倒序):
            for 步长 in [0, -1]:
                with pytest.raises(ValueError, match="正数"):
                    next(区间.range("days", amount=步长))
        assert [x.day for x in islice(正序.range("days"), 4)] == [28, 29, 1]
        assert [x.day for x in islice(倒序.range("days", 2), 3)] == [1, 28]


def test_选装区间可序列化且不修改第三方原类():
    import pickle

    p = pytest.importorskip("pendulum")
    旧方法 = p.Interval.range
    区间 = 日期.时间迭代("2024-02-28", "2024-03-01")
    还原 = pickle.loads(pickle.dumps(区间))
    assert isinstance(还原, p.Interval)
    assert 还原.in_days() == 2
    assert p.Interval.range is 旧方法
    with pytest.raises(ValueError):
        next(还原.range("days", 0))


def test_内置当前时刻保留UTC和每次读取时钟():
    from datetime import UTC

    with patch.object(日期, "_兼容库", return_value=None):
        开始 = datetime.now(UTC)
        结果 = [
            日期.now().datetime(),
            日期.取现行时间().datetime(),
            日期.创建日期时间("now").datetime(),
        ]
        结束 = datetime.now(UTC)
    for 时刻 in 结果:
        assert type(时刻) is _时刻
        assert 时刻.tzinfo is UTC
        assert 开始 <= 时刻 <= 结束


def test_当前秒数每次重新取值并向下取整():
    with patch.object(日期, "_兼容库", return_value=None), patch.object(日期, "time") as 时钟:
        时钟.time_ns.side_effect = [-1, 0, 999_999_999, 1_000_000_000]
        assert [日期.日期到时间戳() for _ in range(4)] == [-1, 0, 0, 1]


def test_选装时间库时保留其当前时间():
    class 自定义时间库:
        class DateTime:
            int_timestamp = 12345

        @staticmethod
        def parse(原文):
            assert 原文 == "now"
            return 自定义时间库.DateTime()

    with patch.object(日期, "_兼容库", return_value=自定义时间库):
        assert 日期.日期到时间戳() == 12345
        assert 日期.now().取时间戳() == 12345
