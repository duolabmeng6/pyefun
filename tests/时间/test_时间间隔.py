"""有向间隔与相对时间的独立样本，以及可选的 Pendulum 3 对照。"""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from pyefun.核心支持库._时间间隔 import _友好时间, _间隔


@pytest.mark.parametrize(
    "起点,终点,预期",
    [
        ("2024-01-31", "2024-02-29", (0, 1, 29, 696, 41760, 2505600, 4)),
        ("2024-01-30", "2024-02-29", (0, 0, 30, 720, 43200, 2592000, 4)),
        ("2024-02-29", "2025-02-28", (0, 11, 365, 8760, 525600, 31536000, 52)),
        ("2024-01-31", "2025-02-28", (1, 13, 394, 9456, 567360, 34041600, 56)),
        ("2024-01-01T23:59:59.9", "2024-01-08T00:00", (0, 0, 7, 144, 8640, 518400, 1)),
        ("2024-01-01T16:00Z", "2024-01-02T00:00+08:00", (0, 0, 1, 0, 0, 0, 0)),
        ("2024-01-01T16:00Z", "2024-01-02T01:02:03.9+08:00", (0, 0, 1, 1, 62, 3723, 0)),
    ],
)
def test_日历单位和实际时长分别计数且可反向(起点, 终点, 预期):
    起点, 终点 = datetime.fromisoformat(起点), datetime.fromisoformat(终点)
    单位 = ("years", "months", "days", "hours", "minutes", "seconds", "weeks")
    assert _间隔(起点, 终点) == dict(zip(单位, 预期, strict=True))
    assert _间隔(终点, 起点) == dict(zip(单位, (-n for n in 预期), strict=True))


def test_上海夏令时结束后同一钟点倒序仍差负一小时():
    上海 = ZoneInfo("Asia/Shanghai")
    前 = datetime.fromtimestamp(684865800, 上海)
    后 = datetime.fromtimestamp(684869400, 上海)
    assert 前 == 后 and (前.fold, 后.fold) == (0, 1)
    assert _间隔(后, 前) == {
        "years": 0,
        "months": 0,
        "days": 0,
        "hours": -1,
        "minutes": -60,
        "seconds": -3600,
        "weeks": 0,
    }
    assert _间隔(前, 后)["seconds"] == 3600
    assert _友好时间(前, 后, "zh") == "1秒钟前"


def test_不混用有时区和无时区时间():
    with pytest.raises(TypeError):
        _间隔(datetime(2024, 1, 1), datetime(2024, 1, 2, tzinfo=UTC))


@pytest.mark.parametrize(
    "偏移,中文,英文",
    [
        (timedelta(), "1秒钟前", "a few seconds ago"),
        (timedelta(microseconds=1), "1秒钟后", "in a few seconds"),
        (timedelta(seconds=-10), "10秒钟前", "a few seconds ago"),
        (timedelta(seconds=11), "11秒钟后", "in 11 seconds"),
        (timedelta(seconds=119), "1分钟后", "in 1 minute"),
        (timedelta(minutes=-119), "1小时前", "1 hour ago"),
        (timedelta(hours=46), "2天后", "in 2 days"),
        (timedelta(days=-7), "1周前", "1 week ago"),
        (timedelta(days=11), "2周后", "in 2 weeks"),
        (timedelta(days=58), "2个月后", "in 2 months"),
        (timedelta(days=351), "1年后", "in 1 year"),
        (timedelta(days=578), "2年后", "in 2 years"),
    ],
)
def test_友好时间的方向单复数和进位(偏移, 中文, 英文):
    当前 = datetime(2024, 1, 1, tzinfo=UTC)
    assert _友好时间(当前 + 偏移, 当前, "zh") == 中文
    assert _友好时间(当前 + 偏移, 当前, "en") == 英文


def test_月末时区和进位边界与可选库对照():
    p = pytest.importorskip("pendulum")
    上海 = ZoneInfo("Asia/Shanghai")
    样本 = [
        (
            datetime.fromisoformat("2024-01-31T23:10:10-10:00"),
            datetime.fromisoformat("2024-02-01T00:40:40+12:00"),
        ),
        (datetime.fromtimestamp(684869400, 上海), datetime.fromtimestamp(684865800, 上海)),
        (datetime.fromisoformat("2024-01-15T15:00+02:00"), datetime(2024, 2, 15, 14, tzinfo=UTC)),
        (datetime.fromisoformat("2020-12-31T01:35+12:00"), datetime(2021, 3, 27, 0, tzinfo=UTC)),
    ]
    for 月, 日 in [(1, 1), (1, 30), (1, 31), (2, 29), (4, 30)]:
        基准 = datetime(2024, 月, 日, 12, 34, 56, 789000, tzinfo=UTC)
        for 天 in [0, 1, 6, 7, 10, 11, 26, 27, 28, 29, 30, 31, 58, 59, 60, 350, 351, 365, 366, 578]:
            for 微秒 in [-1, 0]:
                样本.append((基准, 基准 + timedelta(days=天, microseconds=微秒)))
    for 甲, 乙 in 样本:
        for 起点, 终点 in [(甲, 乙), (乙, 甲)]:
            当前, 目标 = p.instance(起点), p.instance(终点)
            对照 = 当前.diff(目标, abs=False)
            实际 = _间隔(起点, 终点)
            assert 实际 == {单位: getattr(对照, "in_" + 单位)() for 单位 in 实际}, (起点, 终点)
            with patch.object(p.DateTime, "now", return_value=当前):
                for 语言 in ["zh", "en"]:
                    预期 = 目标.diff_for_humans(locale=语言)
                    assert _友好时间(终点, 起点, 语言) == 预期, (起点, 终点, 语言)
