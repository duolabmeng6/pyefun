"""检查 FFmpeg 命令及真实本地短片合成。"""

import shutil
import subprocess
from threading import Event
from unittest.mock import Mock

import pytest

from pyefun.ffmpeg import ffmpeg as f


def test_时长():
    assert f.minNums("01:55", "03:02") == "01:07"
    assert f.minNums("00:00", "01:05:30") == "65:30"
    with pytest.raises(ValueError):
        f.minNums("00:05", "00:04")
    with pytest.raises(ValueError):
        f.minNums("00:00", "03:99")


def test_命令参数(monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(shutil, "which", lambda name: name)
    f.视频_截取_快速("输入 文件.mp4", "00:02", "00:05", "成品.mp4")
    run.assert_called_with(
        [
            "ffmpeg",
            "-nostdin",
            "-n",
            "-ss",
            "00:02",
            "-i",
            "输入 文件.mp4",
            "-t",
            "00:05",
            "-c",
            "copy",
            "成品.mp4",
        ],
        check=True,
    )
    f.视频_删除音频("输入.mp4", "成品.mp4")
    assert "-an" in run.call_args.args[0]
    f.视频_压缩("a.mp4", 64, 300, "b.mp4")
    assert run.call_args.args[0][-5:] == ["-b:a", "64k", "-b:v", "300k", "b.mp4"]
    f.视频_截取("a.mp4", "00:02", "00:07", "b.mp4")
    assert run.call_args.args[0][-2] == "00:05"
    f.视频_切片_ts("a.mp4", "b.m3u8")
    assert "hls" in run.call_args.args[0]
    f.视频_提取音频("a.mp4", "b.m4a")
    assert "-vn" in run.call_args.args[0]
    f.视频_合成("list.txt", "b.mp4")
    assert "concat" in run.call_args.args[0]
    f.音频_MP3转WAV("a.mp3", "b.wav")
    assert run.call_args.args[0][-1] == "b.wav"
    f.音频_截取("a.mp3", "00:01", "00:05", "b.mp3")
    assert run.call_args.args[0][-2] == "00:05"
    f.视频_音频_混合("a.mp3", "b.mp4", "c.mp4")
    assert "1:v:0" in run.call_args.args[0]


@pytest.mark.parametrize("损坏", [True, False])
def test_并发读取素材时按编号拼接或报告首个错误(tmp_path, monkeypatch, 损坏):
    后片已读 = Event()
    素材 = [tmp_path / f"{编号}.mp4" for 编号 in (1, 2, 3, 10)]
    for 片段 in reversed(素材):
        片段.touch()

    def 读取(路径):
        if 路径 == 素材[0]:
            assert 后片已读.wait(5)
        else:
            后片已读.set()
        if 损坏:
            raise ValueError(f"找不到视频流 {路径}")
        return int(路径.stem) * 32, 16, 24, 1, False

    转码 = Mock()
    monkeypatch.setattr(f, "_探测", 读取)
    monkeypatch.setattr(f, "_转码", 转码)
    目标 = tmp_path / "成片.mp4"
    if 损坏:
        with pytest.raises(ValueError) as 错误:
            f.视频_合成多个(tmp_path, 目标)
        assert str(错误.value) == f"找不到视频流 {素材[0]}"
        转码.assert_not_called()
    else:
        f.视频_合成多个(tmp_path, 目标)
        参数 = 转码.call_args.args
        assert list(参数[1:8:2]) == list(map(str, 素材))
        assert 参数[参数.index("-filter_complex") + 1].count("scale=32:16") == 4


@pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="需安装 ffmpeg 和 ffprobe"
)
def test_合成短片(tmp_path):
    folder = tmp_path / "输入 目录"
    folder.mkdir()
    a, b = folder / "10.mp4", folder / "2.mp4"
    for path, color, size, sound in [(a, "red", "64x32", True), (b, "blue", "32x32", False)]:
        source = ["-f", "lavfi", "-i", f"color=c={color}:s={size}:d=0.5:r=24"]
        if sound:
            source.extend(["-f", "lavfi", "-i", "sine=duration=0.5"])
        subprocess.run(["ffmpeg", "-v", "error", *source, str(path)], check=True)
    for filename, func, w in [
        ("双片.mp4", lambda dest: f.视频_合成单个(a, b, dest), 64),
        ("多片.mp4", lambda dest: f.视频_合成多个(folder, dest), 32),
    ]:
        dest = tmp_path / filename
        func(dest)
        width, height, rate, seconds, has_sound = f._探测(dest)
        assert (width, height, rate, has_sound) == (w, 32, 24, True)
        assert seconds == pytest.approx(1, abs=0.05)
        first = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(dest),
                "-frames:v",
                "1",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        assert first[2] > first[0]
