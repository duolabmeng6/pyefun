"""以旧日期对象、标准库和可观察状态为参照。"""

import calendar
import json
import time
from datetime import date, datetime, timedelta
from itertools import accumulate
from unittest.mock import Mock, patch

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

import pyefun as ef


@given(st.integers(0, 4_102_444_800), st.integers(0, 999))
@example(1_700_000_000, 750)
@example(0, 999)
def test_现行时间戳可直接作为日期时间的整数秒输入(秒, 毫秒):
    """d2d8978 将无参返回值改为秒，避免把毫秒数传给整数秒构造器。"""
    with patch.object(time, "time", return_value=秒 + 毫秒 / 1000):
        时间戳 = ef.取现行时间戳()
    assert type(时间戳) is int
    assert 时间戳 == 秒 == ef.日期时间(时间戳).取时间戳()


@given(st.integers(-62_135_596_800, 253_402_271_999))
@example(-62_135_596_800)
@example(253_402_271_999)
@example(-1)
@example(684867599)
@example(684867600)
def test_整数秒经上海时区往返仍是原值(秒):
    assert ef.日期到时间戳(str=秒) == ef.日期时间(秒).取时间戳() == 秒


@given(st.integers(-(10**15), -62_135_596_801) | st.integers(253_402_272_000, 10**15))
@example(-62_135_596_801)
@example(253_402_272_000)
def test_越界秒仍报错(秒):
    with pytest.raises(OverflowError):
        ef.日期到时间戳(秒)


@given(st.datetimes(), st.sampled_from([" ", "T", ""]))
def test_日期文本按UTC解释且与原解析一致(时刻, 分隔):
    if not 分隔:
        时刻 = datetime.combine(时刻.date(), datetime.min.time())
    文本 = 时刻.isoformat(分隔, "seconds") if 分隔 else 时刻.date().isoformat()
    assert (
        ef.日期到时间戳(文本) == ef.日期时间(文本).取时间戳() == calendar.timegm(时刻.timetuple())
    )


@given(
    st.datetimes(min_value=datetime(2, 1, 1), max_value=datetime(9998, 1, 1)), st.integers(-12, 14)
)
def test_显式偏移和小数秒保留旧解析(时刻, 小时):
    文本 = f"{时刻.isoformat()}{小时:+03d}:00"
    assert ef.日期到时间戳(文本) == ef.日期时间(文本).取时间戳()


@pytest.mark.parametrize(
    "值", [True, False, "2023-02-29", "2024-01-01 24:00:00", "2024-01-01X00:00:00"]
)
def test_非标准输入保留结果类型或原异常(值):
    try:
        期望 = ef.日期时间(值).取时间戳()
    except ValueError as 原异常:
        with pytest.raises(type(原异常)):
            ef.日期到时间戳(值)
    else:
        结果 = ef.日期到时间戳(值)
        assert type(结果) is int and 结果 == 期望


@given(st.integers(1900, 2200), st.integers(1, 31))
@example(2024, 31)
def test_跨月往返会截断且不影响副本(年, 日):
    起点 = ef.日期时间(f"{年}-01-{日:02}")
    往返 = 起点.copy().增减日期时间(months=1).增减日期时间(months=-1)
    assert 往返.取日() == min(日, calendar.monthrange(年, 2)[1])
    assert 起点.取日() == 日


@given(
    st.lists(st.sampled_from([None, True, 1, -1, ""]), max_size=16),
    st.sampled_from([0, False, 0.0]),
    st.integers(1, 60_000),
)
def test_时钟只在零或假时停止(继续, 停止, 毫秒):
    回调 = Mock(side_effect=[*继续, 停止])
    with patch("threading.Timer.start"):
        定时器 = ef.时钟(回调, 毫秒)
    with patch.object(定时器.finished, "wait", return_value=False):
        定时器.run()
    assert 定时器.finished.is_set()
    assert 定时器.interval == 毫秒 / 1000
    assert 回调.call_count == len(继续) + 1


_JSON = st.recursive(
    st.none()
    | st.booleans()
    | st.integers()
    | st.floats(allow_nan=False, allow_infinity=False)
    | st.text(),
    lambda 元素: st.lists(元素, max_size=6) | st.dictionaries(st.text(), 元素, max_size=6),
    max_leaves=20,
)


@given(_JSON, st.booleans(), st.booleans(), st.booleans(), st.integers(0, 4))
@example({"路径": "</脚本>&\\/"}, True, False, True, 0)
def test_JSON转义不改变可表示的数据(对象, 网页, 纯英文, 斜杠, 缩进):
    文本 = ef.json到文本(对象, 网页, 纯英文, 斜杠, 缩进)
    assert ef.json加载(文本.encode()) == json.loads(文本) == 对象
    if 网页:
        assert set(文本).isdisjoint("<>&")
    if 纯英文:
        assert 文本.isascii()
    if 斜杠:
        assert "/" not in 文本.replace(r"\/", "")


@given(st.text(), st.binary())
@example("汉\r\n字+/%", b"\xff\r\n")
def test_文本转码保留换行和百分号(文字, 字节):
    assert ef.编码_URL解码(ef.编码_URL编码(文字)) == 文字
    assert ef.编码_UTF8解码(ef.编码_UTF8编码(文字)) == 文字
    assert ef.文本编码转换(字节, "utf8", "utf8") == 字节.decode("utf8", "replace").encode()


@given(st.lists(st.text(alphabet="abc123汉字"), min_size=2, max_size=12))
def test_环境首次设置生效且解析不改变环境(值):
    键 = "PYEFUN_PROPERTY_KEY"
    with patch("os.environ", {}):
        for 文本 in 值:
            assert ef.环境变量_设置(键, 文本) == ef.取环境变量(键) == 值[0]
            assert ef.环境变量_从文本中解析(f"{键}={文本}")[键] == 文本
            assert ef.环境变量_获取(键) == 值[0]


@given(
    st.lists(
        st.tuples(st.text("Abc汉字", min_size=1, max_size=8), st.text("01ab汉字")),
        min_size=1,
        max_size=12,
    )
)
def test_配置重复键以最后一次为准并可重载(修改):
    配置 = ef.配置项()
    预期 = {}
    for 项, 值 in 修改:
        配置.写配置项("设置", 项, 值)
        预期[项.lower()] = 值
    重读 = ef.配置项(配置.取数据())
    assert 重读.取所有结果() == {"设置": 预期}
    for 项, 值 in 预期.items():
        assert 重读.读配置项逻辑值("设置", 项.upper()) == (值 == "1")
        assert 重读.删除配置项("设置", 项)
        assert not 重读.删除配置项("设置", 项)


@given(
    st.dates(min_value=date(1900, 1, 1), max_value=date(2100, 12, 31)),
    st.integers(0, 35),
    st.integers(1, 31),
)
@example(date(2024, 2, 28), 2, 31)
def test_单独改日保留年月且区间包含可达终点(起点, 天数, 日):
    时间 = ef.日期时间(起点.isoformat())
    if 日 > calendar.monthrange(起点.year, 起点.month)[1]:
        with pytest.raises(ValueError):
            时间.设置年月日(day=日)
        assert 时间.取日期() == 起点.isoformat()
    else:
        assert 时间.设置年月日(day=日).取日期() == 起点.replace(day=日).isoformat()
    终点 = 起点 + timedelta(days=天数)
    区间 = ef.时间迭代(起点.isoformat(), 终点.isoformat())
    assert [t.to_date_string() for t in 区间.range("days")] == [
        (起点 + timedelta(days=i)).isoformat() for i in range(天数 + 1)
    ]


@given(st.lists(st.sampled_from(["%Y", "%m", "%d", "%%", "完成", "日", "漢字", "%S"]), min_size=1))
def test_本地化模板只将ASCII片段传入系统(标记):
    时刻 = time.gmtime(1704164645)
    格式化 = time.strftime

    def 系统格式化(模板, 时间):
        assert 模板.isascii()
        return 格式化(模板, 时间)

    with (
        patch.object(time, "localtime", return_value=时刻),
        patch.object(time, "strftime", 系统格式化),
    ):
        assert ef.取现行时间2("".join(标记), True) == "".join(
            格式化(x, 时刻) if x.isascii() else x for x in 标记
        )


@given(st.lists(st.integers(0, 3600), min_size=1, max_size=20))
def test_整秒分段没有计时空隙(分段):
    时刻 = list(accumulate(分段, initial=0))
    with patch.object(time, "perf_counter", side_effect=[*时刻, 时刻[-1]]):
        计时 = ef.时间统计()
        各段 = [计时.取耗时() for _ in 分段]
        assert sum(各段) == 计时.取总耗时() == sum(分段) * 1000
        assert 各段 == [秒 * 1000 for 秒 in 分段]


@given(
    st.text("甲乙汉字abc\r\n\t +%"),
    st.sampled_from(["gbk", "utf-8", "utf-16-le"]),
    st.sampled_from(["utf-8", "gbk", "utf-16-be"]),
)
@example("甲\r乙\n汉字\r\n", "gbk", "utf-8")
def test_显式跨编码与文本输入不改变换行(文字, 来源, 目标):
    assert ef.文本编码转换(文字.encode(来源), 来源, 目标) == 文字.encode(目标)
    assert ef.文本编码转换(文字, "不需要来源编码", 目标) == 文字.encode(目标)


@given(st.integers(0, 20), st.integers(1, 1000))
@example(0, 25)
def test_取消时钟不再调度(次数, 毫秒):
    记录 = []

    def 回调():
        记录.append(1)
        if len(记录) == 次数:
            定时器.cancel()
        if len(记录) > 次数:
            pytest.fail("取消后仍有回调")

    with patch("threading.Timer.start"):
        定时器 = ef.时钟(回调, 毫秒)
    if not 次数:
        定时器.cancel()
    with patch.object(定时器.finished, "wait", side_effect=lambda 间隔: 定时器.finished.is_set()):
        定时器.run()
    assert len(记录) == 次数 and 定时器.finished.is_set()


@given(st.binary(), st.text(), st.text("汉字abc123\r\n"))
def test_Base64区分字节文本且GBK可表示字符往返(原始, 文字, 汉字):
    assert ef.编码_BASE64解码(ef.编码_BASE64编码(原始), True) == 原始
    assert ef.编码_BASE64解码(ef.编码_BASE64编码(文字)) == 文字
    assert ef.编码_GBK解码(ef.编码_GBK编码(汉字)) == 汉字
    转义 = ef.编码_ANSI到USC2(文字)
    assert 转义.isascii()
    assert ef.编码_USC2到ANSI(转义[1:-1]) == 文字


@given(st.text("ab汉字", min_size=1), st.text("cd中文", min_size=1), st.booleans())
def test_环境加载仅覆盖选择的旧值(原始, 更新, 覆盖):
    with patch("os.environ", {"PYEFUN_KEY": 原始}):
        ef.环境变量_从文本中加载至系统(f"PYEFUN_KEY={更新}\nPYEFUN_NEW=1", 覆盖)
        assert ef.取系统所有环境变量() == {"PYEFUN_KEY": 更新 if 覆盖 else 原始, "PYEFUN_NEW": "1"}
