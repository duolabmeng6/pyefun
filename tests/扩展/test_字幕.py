"""时间轴以秒输入，写入字幕时统一换算到毫秒。"""

import math
import shutil
import subprocess
from decimal import Inexact, Rounded, localcontext

import pytest

from pyefun import 人工智能 as ai


def test_srt时间进位和中文换行(tmp_path):
    片段 = [
        ai.字幕片段(0, 1.25, "你好\r\n\r\n世界"),
        (59.9995, 3600.001, "下一段"),
        (360000, 360001, "超过一百小时"),
    ]
    目标 = tmp_path / "中文.srt"
    结果 = ai.生成字幕(iter(片段), 目标)
    assert 结果 == (
        "1\n00:00:00,000 --> 00:00:01,250\n你好\n世界\n\n"
        "2\n00:01:00,000 --> 01:00:00,001\n下一段\n\n"
        "3\n100:00:00,000 --> 100:00:01,000\n超过一百小时\n\n"
    )
    assert 目标.read_bytes() == 结果.encode("utf-8")
    with pytest.raises(FileExistsError):
        ai.生成字幕([], 目标)
    assert 目标.read_bytes() == 结果.encode()


def test_webvtt文本与空结果():
    assert ai.生成字幕([(1.002, 2, "甲 < 乙 & 丙")], 格式="VTT") == (
        "WEBVTT\n\n00:00:01.002 --> 00:00:02.000\n甲 &lt; 乙 &amp; 丙\n\n"
    )
    assert ai.生成字幕([]) == ""
    assert ai.生成字幕([], 格式="vtt") == "WEBVTT\n\n"


def test_字幕毫秒不受调用方的金额精度和舍入陷阱影响():
    with localcontext() as 环境:
        环境.prec = 3
        环境.clear_flags()
        环境.traps[Inexact] = 环境.traps[Rounded] = True
        片段 = [(1234.56789, 1239.5999, "请出示取货码"), (360001, 360002, "结算结束")]
        字幕 = ai.生成字幕(片段, 格式="vtt")
        assert "00:20:34.568 --> 00:20:39.600" in 字幕
        assert "100:00:01.000 --> 100:00:02.000" in 字幕
        assert 环境.prec == 3 and not any(环境.flags.values())


def test_半毫秒两侧按输入的十进制秒数四舍五入():
    临界 = 1.0005
    片段 = [
        (math.nextafter(临界, 0), 临界, " 甲\u2028 乙 "),
        (math.nextafter(临界, math.inf), 1.0015, "丙"),
    ]
    assert ai.生成字幕(片段) == (
        "1\n00:00:01,000 --> 00:00:01,001\n甲\n乙\n\n2\n00:00:01,001 --> 00:00:01,002\n丙\n\n"
    )


@pytest.mark.parametrize(
    "片段",
    [
        [(-1, 2, "负数")],
        [(math.nan, 1, "非数")],
        [(0, math.inf, "无穷")],
        [(0, True, "布尔值")],
        [(2, 2, "零长")],
        [(0, 0.0001, "不足一毫秒")],
        [(1, 2, "一"), (0, 2, "乱序")],
        [(0, 1, "  ")],
        [(0, 1, None)],
    ],
)
def test_坏时间轴不生成残留文件(片段, tmp_path):
    with pytest.raises(ValueError):
        ai.生成字幕(片段, tmp_path / "结果.srt")
    assert not list(tmp_path.iterdir())


def test_不支持或与文件名冲突的字幕格式(tmp_path):
    with pytest.raises(ValueError):
        ai.生成字幕([], 格式="txt")
    with pytest.raises(ValueError):
        ai.生成字幕([], tmp_path / "结果.srt", 格式="vtt")
    assert not list(tmp_path.iterdir())


@pytest.mark.skipif(not shutil.which("ffprobe"), reason="需要系统 ffprobe")
@pytest.mark.parametrize("格式", ["srt", "vtt"])
def test_ffprobe可读取两种字幕的实际时间轴(tmp_path, 格式):
    文件 = tmp_path / f"讲话.{格式}"
    ai.生成字幕([(0.125, 1.125, "第一句"), (2.5, 4.75, "第二句")], 文件)
    输出 = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "packet=pts_time,duration_time",
            "-of",
            "csv=p=0",
            文件,
        ],
        text=True,
    )
    assert 输出.splitlines() == ["0.125000,1.000000", "2.500000,2.250000"]
