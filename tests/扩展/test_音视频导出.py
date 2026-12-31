"""用短片核对 FFmpeg 产生的流、画面与音频，异常场景不依赖系统程序。"""

import inspect
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from unittest.mock import Mock

import pytest

from pyefun import ffmpeg as 媒体
from pyefun.ffmpeg import ffmpeg as 实现
from pyefun.核心支持库._安全写入 import _另存新文件
from tests.集成.check_选装 import 收集示例


def test_多媒体包入口兼容旧参数():
    清单 = Path(__file__).resolve().parents[2] / "docs/技术资料/旧版接口.json"
    旧接口 = json.loads(清单.read_text("utf-8"))["pyefun/ffmpeg/ffmpeg.py"]
    命名空间 = {}
    exec("from pyefun.ffmpeg import *", 命名空间)
    assert set(命名空间) - {"__builtins__"} == set(媒体.__all__)
    assert 旧接口.keys() <= set(媒体.__all__)
    for 名称 in 媒体.__all__:
        assert 命名空间[名称] is getattr(实现, 名称)
        if 名称 in 旧接口:
            参数 = list(inspect.signature(命名空间[名称]).parameters)
            assert 参数[: len(旧接口[名称])] == 旧接口[名称]


@pytest.fixture
def 短片(tmp_path):
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        pytest.skip("需安装 ffmpeg 和 ffprobe")
    文件 = tmp_path / "带声音 片段.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=96x48:r=10:d=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1:sample_rate=16000",
            文件,
        ],
        check=True,
    )
    return 文件


def test_转格式保留画面与可选音轨(短片, tmp_path):
    成片 = 媒体.视频_转换格式(输入文件=短片, 保存地址=tmp_path / "转码 视频.mkv")
    assert 成片 == tmp_path / "转码 视频.mkv"
    宽, 高, 帧率, 时长, 有音频 = 实现._探测(成片)
    assert (宽, 高, 帧率, 有音频) == (96, 48, 10, True)
    assert 时长 == pytest.approx(1, abs=0.15)
    静音 = tmp_path / "静音.mp4"
    媒体.视频_删除音频(str(短片), str(静音))
    无声 = 媒体.视频_转换格式(str(静音), str(tmp_path / "新视频.mp4"))
    assert not 实现._探测(无声)[-1]


def test_复制音轨失败可直接在原位置转码重试(短片, tmp_path):
    目标 = tmp_path / "原声.mp3"
    with pytest.raises(subprocess.CalledProcessError):
        媒体.视频_提取音频(短片, 目标)
    assert not 目标.exists()
    assert 媒体.音频_转换格式(短片, 目标) == 目标
    assert 媒体.媒体_取信息(目标)["音频编码"] == "mp3"


def test_从视频转出可读的音频(短片, tmp_path):
    音轨 = 媒体.音频_转换格式(短片, tmp_path / "一段声音.wav")
    with wave.open(str(音轨), "rb") as 文件:
        assert 文件.getframerate() == 16000
        assert 文件.getnchannels() == 1
        assert 文件.getnframes() / 文件.getframerate() == pytest.approx(1, abs=0.1)
    with pytest.raises(subprocess.CalledProcessError):
        媒体.视频_转换格式(音轨, tmp_path / "无画面.mp4")
    assert not (tmp_path / "无画面.mp4").exists()


def test_读取音视频信息和时长(短片, tmp_path, capsys):
    信息 = 媒体.媒体_取信息(短片)
    assert (信息["宽度"], 信息["高度"], 信息["帧率"]) == (96, 48, 10)
    assert 信息["有视频"] and 信息["有音频"]
    assert 信息["视频编码"] and 信息["音频编码"]
    assert 信息["时长"] == pytest.approx(1, abs=0.1)
    音频 = 媒体.音频_转换格式(短片, tmp_path / "只有声音.wav")
    信息 = 媒体.媒体_取信息(str(音频))
    assert not 信息["有视频"] and 信息["有音频"]
    assert 信息["宽度"] is 信息["高度"] is 信息["帧率"] is None
    assert 信息["音频编码"] == "pcm_s16le"
    assert 信息["采样率"] == 16000 and 信息["声道数"] == 1
    assert 媒体.媒体_取时长(音频) == 信息["时长"]
    assert not capsys.readouterr().out


def test_教程生成预览和封面(短片, tmp_path):
    from PIL import Image

    (示例,) = (片段 for 片段 in 收集示例() if "def 制作预览(" in 片段.源码)
    信息, 预览, 封面 = 示例.运行()["制作预览"](短片, tmp_path)
    assert 信息["宽度"] == 96 and 信息["高度"] == 48
    assert 媒体.媒体_取信息(预览)["有音频"]
    with Image.open(封面) as 图片:
        assert 图片.size == (320, 160)


def test_封面不算画面且未知时长帧率不猜测(tmp_path, monkeypatch):
    路径 = tmp_path / "示例 文件"
    路径.touch()
    封面 = {"codec_type": "video", "width": 16, "disposition": {"attached_pic": 1}}
    视频 = {"codec_type": "video", "width": 96, "avg_frame_rate": "0/0"}
    探测 = Mock(return_value=json.dumps({"streams": [封面, 视频], "format": {"duration": "N/A"}}))
    monkeypatch.setattr(subprocess, "check_output", 探测)
    信息 = 媒体.媒体_取信息(路径)
    assert 信息["宽度"] == 96 and 信息["帧率"] is 信息["时长"] is None
    assert 媒体.媒体_取时长(路径) is None
    assert 探测.call_args.args[0][-1] == str(路径)
    探测.return_value = json.dumps({"streams": [封面, dict(视频, height=48, duration="2")]})
    assert 实现._探测(路径) == (96, 48, 24, 2, False)
    探测.return_value = json.dumps({"streams": [封面, {"codec_type": "audio", "duration": "1.2"}]})
    信息 = 媒体.媒体_取信息(路径)
    assert not 信息["有视频"] and 信息["时长"] == 1.2
    with pytest.raises(ValueError, match="找不到视频流"):
        媒体.视频_合成单个(路径, 路径, tmp_path / "合成.mp4")
    with pytest.raises(FileNotFoundError):
        媒体.媒体_取信息(tmp_path / "缺失")


def test_截图按时间取一帧且越界不生成文件(短片, tmp_path):
    from PIL import Image

    路径 = 媒体.视频_截图(短片, tmp_path / "封面 %03d.png", 时间="00:00:00.5")
    assert 路径.name == "封面 %03d.png"
    with Image.open(路径) as 图片:
        assert 图片.size == (96, 48)
        画面 = 图片.convert("RGB").tobytes()
    目标帧 = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            短片,
            "-vf",
            "select=eq(n\\,5)",
            "-frames:v",
            "1",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    assert 画面 == 目标帧
    封面 = 媒体.视频_截图(短片, tmp_path / "第一帧.jpg")
    assert 封面.read_bytes().startswith(b"\xff\xd8")
    with pytest.raises(subprocess.CalledProcessError):
        媒体.视频_截图(短片, tmp_path / "越界.jpg", 2)
    assert not (tmp_path / "越界.jpg").exists()


@pytest.mark.parametrize(
    "时间", [-1, float("nan"), float("inf"), True, "00:60", "坏时间", "01:02.x"]
)
def test_截图排除无效的时间(时间):
    with pytest.raises(ValueError):
        媒体.视频_截图("片段.mp4", "截图.png", 时间)


def test_截图要求图片文件名():
    with pytest.raises(ValueError, match="图片"):
        媒体.视频_截图("片段.mp4", "视频.mp4")


def test_缩放保持音轨且可指定一个或两个尺寸(短片, tmp_path):
    for 参数, 预期 in [
        ({"宽度": 64}, (64, 32)),
        ({"高度": 20}, (40, 20)),
        ({"宽度": 50, "高度": 50}, (50, 50)),
    ]:
        目标 = tmp_path / f"缩放 {预期[0]}.mp4"
        成片 = 媒体.视频_调整尺寸(短片, 目标, **参数)
        宽, 高, _, 时长, 有声 = 实现._探测(成片)
        assert (宽, 高) == 预期
        assert 有声 and 时长 == pytest.approx(1, abs=0.1)


@pytest.mark.parametrize(
    "参数", [{}, {"宽度": 0}, {"高度": -1}, {"宽度": True}, {"宽度": 12.5}, {"高度": "2:4"}]
)
def test_缩放拒绝无效尺寸(参数):
    with pytest.raises(ValueError, match="宽度|高度"):
        媒体.视频_调整尺寸("输入.mp4", "输出.mp4", **参数)


def test_导出只处理本地文件且不覆盖(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    输入 = Path("-输入 & 片段.mp4")
    输入.write_bytes(b"original")
    运行 = Mock()
    monkeypatch.setattr(实现, "_转码", 运行)
    with pytest.raises(FileNotFoundError):
        媒体.视频_转换格式("不存在.mp4", "结果.mp4")
    with pytest.raises(FileExistsError):
        媒体.视频_转换格式(输入, 输入)
    with pytest.raises(ValueError):
        媒体.音频_转换格式(输入, "没有扩展名")
    运行.assert_not_called()
    assert 输入.read_bytes() == b"original"


def test_转码中断不留下残片或覆盖并发创建的文件(tmp_path, monkeypatch):
    输入 = tmp_path / "-电影 & 片段.mp4"
    输入.touch()
    目标 = tmp_path / "成品.mp4"

    def 编码(*参数):
        assert 参数[参数.index("-i") + 1] == 输入
        assert 参数[参数.index("-protocol_whitelist") + 1] == "file"
        参数[-1].write_bytes(b"partial")
        raise subprocess.CalledProcessError(1, "ffmpeg")

    monkeypatch.setattr(实现, "_转码", 编码)
    with pytest.raises(subprocess.CalledProcessError):
        媒体.视频_转换格式(输入, 目标)
    assert list(tmp_path.iterdir()) == [输入]

    def 同时写入(*参数):
        目标.write_bytes(b"other")
        参数[-1].write_bytes(b"encoded")

    monkeypatch.setattr(实现, "_转码", 同时写入)
    with pytest.raises(FileExistsError):
        媒体.视频_转换格式(输入, 目标)
    assert 目标.read_bytes() == b"other"
    assert set(tmp_path.iterdir()) == {输入, 目标}


def test_缺少系统程序和备用包时提示安装方法(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: None)
    monkeypatch.setitem(sys.modules, "imageio_ffmpeg", None)
    with pytest.raises(ModuleNotFoundError) as 错误:
        实现._转码("-version")
    assert "pyefun[video]" in 错误.value.__notes__[0]


def test_不支持硬链接时独占复制且清理失败的副本(tmp_path, monkeypatch):
    原件 = tmp_path / "已转码.wav"
    原件.write_bytes(b"audio")
    结果 = tmp_path / "新音频.wav"
    monkeypatch.setattr(Path, "hardlink_to", Mock(side_effect=OSError))
    _另存新文件(原件, 结果)
    assert 结果.read_bytes() == b"audio"
    with pytest.raises(FileExistsError):
        _另存新文件(原件, 结果)
    monkeypatch.setattr(shutil, "copyfileobj", Mock(side_effect=OSError))
    with pytest.raises(OSError):
        _另存新文件(原件, tmp_path / "空间不足.wav")
    assert set(tmp_path.iterdir()) == {原件, 结果}


@pytest.mark.parametrize("附带切片", [True, False])
def test_拒绝空文件和多文件格式(tmp_path, monkeypatch, 附带切片):
    原件 = tmp_path / "原始.mp4"
    原件.touch()

    def 生成(*参数):
        文件 = 参数[-1]
        if 附带切片:
            文件.write_bytes(b"index")
            文件.with_suffix(".ts").touch()
        else:
            文件.touch()

    monkeypatch.setattr(实现, "_转码", 生成)
    with pytest.raises(ValueError, match="单个非空文件"):
        媒体.视频_转换格式(原件, tmp_path / "不完整.m3u8")
    assert list(tmp_path.iterdir()) == [原件]
