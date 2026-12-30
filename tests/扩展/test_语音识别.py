"""不下载模型，用本地声波、静音和可控的引擎结果核对分段。"""

import shutil
import struct
import subprocess
import sys
import wave
from math import ceil
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pyefun import 人工智能 as ai


def 写录音(路径, 振幅, 采样率=16000):
    with wave.open(str(路径), "wb") as 文件:
        文件.setparams((1, 2, 采样率, 0, "NONE", ""))
        for 值, 秒 in 振幅:
            文件.writeframes(struct.pack("<h", 值) * int(采样率 * 秒))
    return 路径


@pytest.fixture
def 模型(tmp_path, monkeypatch):
    路径 = tmp_path / "本地模型"
    路径.mkdir()
    for 名称 in [
        "tokens.txt",
        "model.int8.onnx",
        "tiny-encoder.int8.onnx",
        "tiny-decoder.int8.onnx",
        "tiny-tokens.txt",
    ]:
        (路径 / 名称).write_bytes(b"mock")
    工厂 = Mock()
    引擎 = Mock()
    for 入口 in (工厂.from_paraformer, 工厂.from_whisper, 工厂.from_sense_voice):
        入口.return_value = 引擎
    引擎.create_stream.return_value.result = SimpleNamespace(text="  你好  ")
    monkeypatch.setitem(sys.modules, "sherpa_onnx", SimpleNamespace(OfflineRecognizer=工厂))
    return 路径, 工厂, 引擎


def test_可选模型与本地要求():
    列表 = ai.取语音模型列表()
    教程 = (Path(__file__).parents[2] / "docs/使用教程/语音处理.md").read_text(encoding="utf-8")
    assert {项["模型"] for 项 in 列表} == {
        "paraformer-zh",
        "paraformer-chuan",
        "sensevoice",
        "sensevoice-yue",
        "sensevoice-nano",
        "fireredasr2-ctc",
        "fireredasr2",
        "telespeech",
        "dolphin",
        "wenet-wu",
        "wenet-yue",
        "x-asr",
        "zipformer-small",
        "qwen3-asr",
        "funasr-nano",
        "whisper-tiny",
        "whisper-base",
    }
    for 项 in 列表:
        assert 项["建议内存MiB"] > 0
        assert 项["下载地址"].endswith("/" + 项["目录名"] + ".tar.bz2")
        assert len(bytes.fromhex(项["SHA256"])) == 32
        行 = next(行 for 行 in 教程.splitlines() if 项["下载地址"] in 行)
        assert f"[`{项['模型']}`]({项['下载地址']})" in 行
        assert 项["解压字节数"] > 0
        下载 = ceil(项["下载字节数"] / 2**20)
        解压 = ceil(项["解压字节数"] / 2**20)
        assert f"|{项['厂商']}|{项['适用场景']}|{下载} MiB|{解压} MiB|" in 行
        assert 行.endswith(f"|{项['建议内存MiB']} MiB|")
    assert len({项["目录名"] for 项 in 列表}) == len(列表)
    列表[0]["模型"] = ""
    assert ai.取语音模型列表()[0]["模型"]


def test_按厂商或团队筛选不加载识别引擎(monkeypatch):
    monkeypatch.setitem(sys.modules, "sherpa_onnx", None)
    assert {项["模型"] for 项 in ai.取语音模型列表(厂商="小红书")} == {
        "fireredasr2-ctc",
        "fireredasr2",
    }
    assert "wenet-wu" in {项["模型"] for 项 in ai.取语音模型列表("aslp")}
    assert ai.取语音模型列表("不存在") == []
    assert ai.取语音模型列表("") == ai.取语音模型列表()


def test_模型不存在或参数错误不联网(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "sherpa_onnx", None)
    with pytest.raises(FileNotFoundError, match="模型"):
        ai.离线语音识别(tmp_path)
    for 参数 in (
        {"模型": "未知"},
        {"线程数": 0},
        {"线程数": True},
        {"语言": "en"},
        {"模型": "whisper-base", "语言": "无效"},
        {"模型": "funasr-nano", "语言": "de"},
        {"模型": "qwen3-asr", "语言": "无效"},
        {"分段秒数": 30},
        {"静音阈值": -1},
    ):
        with pytest.raises(ValueError):
            ai.离线语音识别(tmp_path, **参数)
    for 文件 in ("tokens.txt", "model.int8.onnx"):
        (tmp_path / 文件).write_bytes(b"mock")
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[asr\]"):
        ai.离线语音识别(tmp_path)


def test_按停顿分段并复用引擎(模型, tmp_path):
    路径, 工厂, 引擎 = 模型
    录音 = 写录音(tmp_path / "中文.wav", [(0, 1), (2500, 1), (0, 2), (-3000, 1), (0, 1)])
    识别器 = ai.离线语音识别(路径)
    两段 = 识别器.识别(录音)
    assert [段.文本 for 段 in 两段] == ["你好", "你好"]
    assert 0.6 <= 两段[0].开始时间 <= 1 < 2 <= 两段[0].结束时间 < 3
    assert 3.6 <= 两段[1].开始时间 <= 4 < 5 <= 两段[1].结束时间 <= 6
    assert 识别器.转文字(录音) == "你好\n你好"
    assert 识别器.转字幕(录音) == ai.生成字幕(两段)
    工厂.from_paraformer.assert_called_once()
    assert 引擎.decode_stream.call_count == 6
    assert ai.语音转文字(录音, 路径) == "你好\n你好"
    目标 = tmp_path / "录音.vtt"
    assert ai.语音转字幕(录音, 路径, 目标) == ai.生成字幕(两段, 格式="vtt")
    assert 目标.read_text("utf-8").startswith("WEBVTT")
    assert ai.音频转字幕 is ai.语音转字幕


def test_长句分段与静音不会编造字幕(模型, tmp_path):
    路径, 工厂, 引擎 = 模型
    识别器 = ai.离线语音识别(路径, 模型="sensevoice", 分段秒数=2, 语言="zh")
    assert 工厂.from_sense_voice.call_args.kwargs["language"] == "zh"
    录音 = 写录音(tmp_path / "静音.wav", [(0, 3), (2, 1)])
    assert 识别器.转字幕(录音) == ""
    引擎.decode_stream.assert_not_called()
    连续 = 写录音(tmp_path / "连续.wav", [(-32768, 5.2)])
    结果 = 识别器.识别(连续)
    assert 结果 == [(0, 2, "你好"), (2, 4, "你好"), (4, 5.2, "你好")]
    引擎.create_stream.return_value.result.text = ""
    assert 识别器.识别(连续) == []


def test_过滤开头单独的短促碰撞声(模型, tmp_path):
    路径, _, 引擎 = 模型
    录音 = 写录音(tmp_path / "碰撞.wav", [(421, 0.06), (0, 0.64), (9000, 3), (0, 1)])
    结果 = ai.离线语音识别(路径).识别(录音)
    assert len(结果) == 1
    assert 0.5 <= 结果[0].开始时间 <= 0.7
    引擎.decode_stream.assert_called_once()


def test_原生时间戳加分段偏移且不越界(模型, tmp_path):
    路径, 工厂, 引擎 = 模型
    录音 = 写录音(tmp_path / "分段.wav", [(1500, 4)])
    引擎.create_stream.return_value.result = SimpleNamespace(
        text="甲乙",
        segment_texts=["甲", "乙"],
        segment_timestamps=[0.1, 1.1],
        segment_durations=[0.8, 1.2],
    )
    识别器 = ai.离线语音识别(路径, 模型="whisper-tiny", 语言="zh", 分段秒数=2)
    结果 = 识别器.识别(录音)
    assert 工厂.from_whisper.call_args.kwargs["enable_segment_timestamps"] is True
    assert 结果 == [(0.1, 0.9, "甲"), (1.1, 2, "乙"), (2.1, 2.9, "甲"), (3.1, 4, "乙")]
    引擎.create_stream.return_value.result.segment_durations = []
    assert 识别器.识别(录音) == [(0, 2, "甲乙"), (2, 4, "甲乙")]


def test_识别前拒绝缺失录音及已存在字幕(模型, tmp_path):
    路径, _, 引擎 = 模型
    录音 = 写录音(tmp_path / "声音.wav", [(2000, 1)])
    with pytest.raises(FileNotFoundError):
        ai.语音转文字(tmp_path / "缺失.wav", 路径)
    目标 = tmp_path / "已有.srt"
    目标.write_bytes(b"old")
    with pytest.raises(FileExistsError):
        ai.语音转字幕(录音, 路径, 目标)
    assert 目标.read_bytes() == b"old"
    引擎.decode_stream.assert_not_called()


@pytest.mark.parametrize("阈值", [0, 100, 255, 256, 32767])
def test_帧内只有一个采样越过阈值也要计时(模型, tmp_path, 阈值):
    路径, _, 引擎 = 模型
    录音 = tmp_path / "轻声.wav"
    安静 = [阈值, -阈值] * 160
    发声 = 安静.copy()
    发声[137] = -阈值 - 1
    采样 = 安静 * 15 + 发声 * 4 + 安静 * 24 + 发声 + 安静 * 25
    采样 += 发声 * 3 + 安静 * 25 + 安静 * 12 + 发声 * 4 + 安静[:17]
    with wave.open(str(录音), "wb") as 文件:
        文件.setparams((1, 2, 16000, 0, "NONE", ""))
        文件.writeframes(struct.pack(f"<{len(采样)}h", *采样))

    识别器 = ai.离线语音识别(路径, 静音阈值=阈值)
    结果 = 识别器.识别(录音)
    # 连续 24 帧安静不足半秒。孤立的三帧短响不成段。尾段带 17 个采样。
    assert 结果 == [(0.1, 1.38, "你好"), (1.98, len(采样) / 16000, "你好")]
    调用 = 引擎.create_stream.return_value.accept_waveform.call_args_list
    for 参数, 原始 in zip(调用, [采样[5 * 320 : 69 * 320], 采样[99 * 320 :]], strict=True):
        采样率, 声音 = 参数.args
        assert 采样率 == 16000
        assert list(声音) == [值 / 32768 for 值 in 原始]


@pytest.mark.parametrize("缺失字节", [1, 64])
def test_截断的录音不保留残缺字幕(模型, tmp_path, 缺失字节):
    路径, _, _ = 模型
    录音 = 写录音(tmp_path / "中断.wav", [(2000, 1), (0, 1), (2000, 1)])
    录音.write_bytes(录音.read_bytes()[:-缺失字节])
    with pytest.raises(ValueError, match="WAV"):
        ai.语音转字幕(录音, 路径, tmp_path / "残缺.srt")
    assert not (tmp_path / "残缺.srt").exists()


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="需要系统 ffmpeg")
def test_外部解码只取本地音轨并检查失败(模型, tmp_path):
    路径, _, _ = 模型
    录音 = 写录音(tmp_path / "测试 8k.wav", [(2500, 1)], 8000)
    assert ai.语音转文字(录音, 路径) == "你好"
    损坏 = tmp_path / "损坏.mp3"
    损坏.write_bytes(b"broken")
    with pytest.raises(subprocess.CalledProcessError):
        ai.语音转字幕(损坏, 路径, tmp_path / "结果.srt")
    assert not (tmp_path / "结果.srt").exists()
