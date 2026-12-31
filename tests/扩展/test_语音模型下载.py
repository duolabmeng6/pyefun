"""用小型内存压缩包代替外网，真实校验、筛选、安装和复用模型文件。"""

import errno
import hashlib
import shutil
import sys
import tarfile
import wave
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call
from urllib import request

import pytest

from pyefun import 人工智能 as ai
from pyefun.人工智能 import _语音模型


class 响应(BytesIO):
    status = 200

    def geturl(self):
        return "https://example.invalid/模型"

    def read(self, size=-1):
        assert 0 < size <= 1024**2
        return super().read(min(size, 53))


@pytest.fixture
def 准备(tmp_path, monkeypatch):
    目录 = tmp_path / "缓存"
    monkeypatch.setenv("PYEFUN_ASR_CACHE", str(目录))
    monkeypatch.delenv("PYEFUN_ASR_BASE_URL", raising=False)
    入口 = Mock()
    monkeypatch.setattr(request, "urlopen", 入口)
    工厂 = Mock()
    引擎 = 工厂.from_paraformer.return_value
    引擎.create_stream.return_value.result = SimpleNamespace(text="早上好")
    monkeypatch.setitem(sys.modules, "sherpa_onnx", SimpleNamespace(OfflineRecognizer=工厂))

    def 制作(模型="paraformer-zh", *, 故障=""):
        配置 = _语音模型._预设[模型]
        数据 = BytesIO()
        with tarfile.open(fileobj=数据, mode="w:bz2") as 包:
            for 名称 in (*配置.文件, "test_wavs/0.wav", "convert.py", "../../越界.txt"):
                项 = tarfile.TarInfo(配置.目录名 + "/" + 名称)
                if 名称 == 配置.文件[0]:
                    if 故障 == "缺少":
                        continue
                    if 故障 == "链接":
                        项.type = tarfile.SYMTYPE
                        项.linkname = "../越界"
                    if 故障 == "重复":
                        项.size = 1
                        包.addfile(项, BytesIO(b"1"))
                项.size = 4
                包.addfile(项, BytesIO(b"test"))
        内容 = 数据.getvalue()
        摘要 = hashlib.sha256(内容).hexdigest()
        测试包 = 配置._replace(字节数=len(内容), 解压字节数=4 * len(配置.文件), 摘要=摘要)
        monkeypatch.setitem(_语音模型._预设, 模型, 测试包)
        入口.side_effect = lambda *args, **kwargs: 响应(内容)
        return 内容

    内容 = 制作()
    return SimpleNamespace(目录=目录, 请求=入口, 制作=制作, 内容=内容, 工厂=工厂)


def test_省略目录自动下载与离线复用(准备, tmp_path):
    录音 = tmp_path / "会议.wav"
    with wave.open(str(录音), "wb") as 音频:
        音频.setparams((1, 2, 16000, 0, "NONE", ""))
        音频.writeframes(b"\x00\x02" * 16000)
    assert ai.语音转文字(录音) == "早上好"
    路径 = ai.下载语音模型()
    assert 路径 == 准备.目录 / ai.取语音模型列表()[0]["目录名"]
    assert (路径 / "model.int8.onnx").read_bytes() == b"test"
    assert not (路径 / "convert.py").exists() and not (路径 / "test_wavs").exists()
    assert not list(tmp_path.rglob("越界.txt"))
    assert 准备.工厂.from_paraformer.call_args.kwargs["paraformer"] == str(路径 / "model.int8.onnx")
    目标 = tmp_path / "会议.vtt"
    assert ai.语音转字幕(录音, 保存地址=目标, 自动下载=False).startswith("WEBVTT")
    assert "早上好" in ai.音频转字幕(录音, 路径)
    assert ai.离线语音识别(自动下载=False).转文字(录音) == "早上好"
    准备.请求.assert_called_once()


def test_只读本地与无效参数都不下载(准备, tmp_path, monkeypatch):
    ai.取语音模型列表()
    with pytest.raises(FileNotFoundError):
        ai.离线语音识别(自动下载=False)
    with pytest.raises(FileNotFoundError):
        ai.离线语音识别(tmp_path / "缺少")
    with pytest.raises(FileNotFoundError):
        ai.语音转文字(tmp_path / "缺少.wav")
    with pytest.raises(ValueError):
        ai.离线语音识别(语言="无效")
    with pytest.raises(ValueError):
        ai.下载语音模型("../模型")
    with pytest.raises(TypeError):
        ai.离线语音识别(自动下载="False")
    文件 = tmp_path / "已有.srt"
    文件.write_text("old", encoding="utf-8")
    with pytest.raises(FileExistsError):
        ai.语音转字幕(文件, 保存地址=文件)
    monkeypatch.setitem(sys.modules, "sherpa_onnx", None)
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[asr\]"):
        ai.离线语音识别()
    准备.请求.assert_not_called()
    assert not 准备.目录.exists()


def test_手动预下载可选目录进度与镜像(准备, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "sherpa_onnx", None)
    monkeypatch.setenv("PYEFUN_ASR_BASE_URL", "https://mirror.example.invalid/asr/")
    数据 = 准备.制作("whisper-base")
    记录 = []
    目录 = ai.下载语音模型(
        "whisper-base", tmp_path, 进度回调=lambda n, total: 记录.append((n, total))
    )
    assert sorted(p.name for p in 目录.glob("*.onnx")) == [
        "base-decoder.int8.onnx",
        "base-encoder.int8.onnx",
    ]
    assert 记录[-1] == (len(数据), len(数据)) and len(记录) > 1
    assert (
        准备.请求.call_args.args[0]
        == "https://mirror.example.invalid/asr/" + 目录.name + ".tar.bz2"
    )
    assert ai.下载语音模型("whisper-base", tmp_path) == 目录
    准备.请求.assert_called_once()


def test_显式同意下载到指定父目录(准备, tmp_path):
    目标 = tmp_path / "模型"
    ai.离线语音识别(目标, 自动下载=True)
    ai.离线语音识别(目标)
    assert len(list(目标.iterdir())) == 1
    准备.请求.assert_called_once()


def test_同时计算下载和解压空间但复用时无需额外空间(准备, monkeypatch):
    空间 = SimpleNamespace(free=len(准备.内容) + 7)
    检查 = Mock(return_value=空间)
    monkeypatch.setattr(shutil, "disk_usage", 检查)
    with pytest.raises(OSError, match="空间不足") as 异常:
        ai.下载语音模型()
    assert 异常.value.errno == errno.ENOSPC
    检查.assert_called_once_with(准备.目录)
    准备.请求.assert_not_called()
    assert not list(准备.目录.iterdir())
    空间.free += 1  # 两个 4 字节模型文件和压缩包正好能放下。
    路径 = ai.下载语音模型()
    空间.free = 0
    assert ai.下载语音模型() == 路径
    ai.离线语音识别(自动下载=False)
    准备.请求.assert_called_once()
    assert 检查.call_count == 2


@pytest.mark.parametrize("大小", [7, 9])
def test_解压大小与登记不符时不保留模型(准备, monkeypatch, 大小):
    名称 = "paraformer-zh"
    配置 = _语音模型._预设[名称]._replace(解压字节数=大小)
    monkeypatch.setitem(_语音模型._预设, 名称, 配置)
    with pytest.raises(OSError, match="解压"):
        ai.下载语音模型()
    assert not list(准备.目录.iterdir())


@pytest.mark.parametrize(
    "名称,入口",
    [
        ("sensevoice-nano", "from_sense_voice"),
        ("telespeech", "from_telespeech_ctc"),
        ("fireredasr2-ctc", "from_fire_red_asr_ctc"),
        ("fireredasr2", "from_fire_red_asr"),
        ("dolphin", "from_dolphin_ctc"),
        ("wenet-yue", "from_wenet_ctc"),
        ("wenet-wu", "from_wenet_ctc"),
        ("x-asr", "from_transducer"),
        ("zipformer-small", "from_zipformer_ctc"),
    ],
)
def test_只下载所选国内模型并连接对应引擎(准备, 名称, 入口):
    准备.制作(名称)
    ai.离线语音识别(模型=名称, 线程数=3)
    配置 = _语音模型._预设[名称]
    准备.请求.assert_called_once_with(配置.下载地址, timeout=120)
    工厂 = getattr(准备.工厂, 入口)
    工厂.assert_called_once()
    参数 = 工厂.call_args.kwargs
    assert 参数["provider"] == "cpu" and 参数["num_threads"] == 3
    目录 = 准备.目录 / 配置.目录名
    assert list(准备.目录.iterdir()) == [目录]
    文件参数 = {
        "fireredasr2": ("tokens", "encoder", "decoder"),
        "x-asr": ("tokens", "encoder", "decoder", "joiner"),
    }.get(名称, ("tokens", "model"))
    for 键, 文件名 in zip(文件参数, 配置.文件, strict=True):
        assert 参数[键] == str(目录 / 文件名)
        assert 文件名.startswith(键)
        assert Path(参数[键]).read_bytes() == b"test"
    ai.离线语音识别(模型=名称, 自动下载=False)
    准备.请求.assert_called_once()


def test_预下载不能误用父目录中其他模型的同名文件(准备, tmp_path):
    (tmp_path / "tokens.txt").write_bytes(b"other")
    (tmp_path / "model.int8.onnx").write_bytes(b"other")
    目标 = ai.下载语音模型(模型目录=tmp_path)
    assert 目标.parent == tmp_path
    assert (目标 / "tokens.txt").read_bytes() == b"test"
    assert (tmp_path / "tokens.txt").read_bytes() == b"other"
    准备.请求.assert_called_once()


@pytest.mark.parametrize(
    "名称,入口,目录名,语言,语种,文件",
    [
        (
            "qwen3-asr",
            "from_qwen3_asr",
            "tokenizer",
            "yue",
            "Cantonese",
            {
                "conv_frontend": "conv_frontend.onnx",
                "encoder": "encoder.int8.onnx",
                "decoder": "decoder.int8.onnx",
            },
        ),
        (
            "funasr-nano",
            "from_funasr_nano",
            "Qwen3-0.6B",
            "zh",
            "中文",
            {
                "encoder_adaptor": "encoder_adaptor.int8.onnx",
                "llm": "llm.int8.onnx",
                "embedding": "embedding.int8.onnx",
            },
        ),
    ],
)
def test_完整解压分词器并逐段指定语言(准备, tmp_path, 名称, 入口, 目录名, 语言, 语种, 文件):
    准备.制作(名称)
    录音 = tmp_path / "长句.wav"
    with wave.open(str(录音), "wb") as 音频:
        音频.setparams((1, 2, 16000, 0, "NONE", ""))
        音频.writeframes(b"\x00\x02" * 16000 * 18)
    工厂 = getattr(准备.工厂, 入口)
    流 = 工厂.return_value.create_stream.return_value
    流.result = SimpleNamespace(text="早上好")
    识别器 = ai.离线语音识别(模型=名称, 语言=语言, 分段秒数=28)
    assert 识别器.识别(录音) == [(0, 12, "早上好"), (12, 18, "早上好")]
    assert 流.set_option.call_count == 2
    流.set_option.assert_called_with("language", 语种)
    目录 = ai.下载语音模型(名称)
    参数 = 工厂.call_args.kwargs
    for 键, 文件名 in 文件.items():
        assert 参数[键] == str(目录 / 文件名)
    assert 参数["tokenizer"] == str(目录 / 目录名)
    assert (目录 / 目录名 / "vocab.json").read_bytes() == b"test"
    assert 参数["max_new_tokens"] == (256 if 名称 == "qwen3-asr" else 512)
    (目录 / 目录名 / "merges.txt").unlink()
    with pytest.raises(FileNotFoundError, match="merges.txt"):
        ai.离线语音识别(模型=名称)
    工厂.assert_called_once()
    准备.请求.assert_called_once()


def test_镜像和回调参数错误不发请求(准备, monkeypatch):
    with pytest.raises(TypeError):
        ai.下载语音模型(进度回调="显示进度")
    for 地址 in ("http://mirror.invalid", "https://user@mirror.invalid", "file:///models"):
        monkeypatch.setenv("PYEFUN_ASR_BASE_URL", 地址)
        with pytest.raises(ValueError, match="HTTPS"):
            ai.下载语音模型()
    准备.请求.assert_not_called()


@pytest.mark.parametrize(
    "名称,入口", [("qwen3-asr", "from_qwen3_asr"), ("funasr-nano", "from_funasr_nano")]
)
def test_热词在本机逐段使用并且不写入缓存(准备, tmp_path, 名称, 入口):
    准备.制作(名称)
    流 = getattr(准备.工厂, 入口).return_value.create_stream.return_value
    流.result = SimpleNamespace(text="大希律王")
    录音 = tmp_path / "历史课.wav"
    with wave.open(str(录音), "wb") as 音频:
        音频.setparams((1, 2, 16000, 0, "NONE", ""))
        音频.writeframes(b"\x00\x02" * 16000 * 13)
    热词 = [" 大希律王 ", "犹地亚王", "大希律王"]
    assert ai.语音转文字(录音, 模型=名称, 热词=热词) == "大希律王\n大希律王"
    assert 流.set_option.call_args_list == [call("hotwords", "大希律王,犹地亚王")] * 2
    流.reset_mock()
    字幕 = ai.音频转字幕(录音, 模型=名称, 语言="zh", 热词="大希律王，犹地亚王", 自动下载=False)
    assert 字幕.count("大希律王") == 2
    assert 流.set_option.call_args_list.count(call("hotwords", "大希律王,犹地亚王")) == 2
    assert 流.set_option.call_count == 4
    流.reset_mock()
    ai.离线语音识别(模型=名称).转文字(录音)
    流.set_option.assert_not_called()
    准备.请求.assert_called_once()
    assert "大希律王" not in str(准备.请求.call_args)
    assert "大希律王" not in (ai.下载语音模型(名称) / ".pyefun.json").read_text("utf-8")


def test_热词无效时不会下载模型(准备):
    assert {项["模型"] for 项 in ai.取语音模型列表() if 项["支持热词"]} == {
        "qwen3-asr",
        "funasr-nano",
    }
    with pytest.raises(ValueError, match="不支持热词"):
        ai.离线语音识别(热词="地名")
    for 参数 in (123, [None], b"abc"):
        with pytest.raises(TypeError, match="热词"):
            ai.离线语音识别(模型="funasr-nano", 热词=参数)
    for 参数 in ("字" * 43, "姓名\0地名"):
        with pytest.raises(ValueError, match="热词"):
            ai.离线语音识别(模型="qwen3-asr", 热词=参数)
    准备.请求.assert_not_called()


@pytest.mark.parametrize("中断", [RuntimeError, TimeoutError])
def test_进度回调中断后可重新下载(准备, 中断):
    def 停止(已收, 总量):
        raise 中断("停止")

    with pytest.raises(中断, match="停止"):
        ai.下载语音模型(进度回调=停止)
    准备.请求.assert_called_once()
    assert not list(准备.目录.iterdir())
    assert ai.下载语音模型().is_dir()
    assert 准备.请求.call_count == 2


@pytest.mark.parametrize("中断方式", ["连接中断", "提前结束", "镜像只支持全量"])
def test_下载中断时按已收字节续传或从头重试(准备, 中断方式):
    内容 = 准备.内容
    断点 = len(内容) // 2

    class 前半段(响应):
        def read(self, size=-1):
            if self.tell() == 断点 and 中断方式 == "连接中断":
                raise ConnectionResetError("连接中断")
            return super().read(size)

    class 后半段(响应):
        status = 206
        headers = {"Content-Range": f"bytes {断点}-{len(内容) - 1}/{len(内容)}"}

    第二次 = 响应(内容) if 中断方式 == "镜像只支持全量" else 后半段(内容[断点:])
    准备.请求.side_effect = [前半段(内容[:断点]), 第二次]
    记录 = []
    目录 = ai.下载语音模型(进度回调=lambda n, total: 记录.append(n))
    assert (目录 / "tokens.txt").read_bytes() == b"test"
    首次, 续传 = 准备.请求.call_args_list
    assert 续传.args[0].full_url == 首次.args[0]
    assert 续传.args[0].get_header("Range") == f"bytes={断点}-"
    assert 记录 == sorted(set(记录)) and 记录[-1] == len(内容)


@pytest.mark.parametrize("故障", ["错位", "内容被替换", "再次中断", "非加密地址"])
def test_重试一次失败后不发布缓存(准备, 故障):
    内容 = 准备.内容
    断点 = 25

    class 续传(响应):
        status = 206
        headers = {
            "Content-Range": f"bytes {0 if 故障 == '错位' else 断点}-{len(内容) - 1}/{len(内容)}"
        }

        def geturl(self):
            return "http://mirror.invalid" if 故障 == "非加密地址" else super().geturl()

    后段 = 内容[断点:]
    if 故障 == "内容被替换":
        后段 = bytes(len(后段))
    elif 故障 == "再次中断":
        后段 = 后段[:20]
    准备.请求.side_effect = [响应(内容[:断点]), 续传(后段)]
    with pytest.raises(OSError):
        ai.下载语音模型()
    assert 准备.请求.call_count == 2
    assert not list(准备.目录.iterdir())


@pytest.mark.parametrize("故障", ["缺少", "链接", "重复", "截断", "多余", "篡改", "断网"])
def test_包损坏时不发布缓存(准备, 故障):
    内容 = 准备.制作(故障=故障)
    if 故障 in ("截断", "多余", "篡改"):
        错误包 = {"截断": 内容[:-1], "多余": 内容 + b"!", "篡改": bytes(len(内容))}
        准备.请求.side_effect = lambda *a, **kw: 响应(错误包[故障])
    if 故障 == "断网":
        准备.请求.side_effect = TimeoutError("断网")
    with pytest.raises(OSError):
        ai.下载语音模型()
    assert not 准备.目录.exists() or not list(准备.目录.iterdir())


def test_并发只下载一次且不覆盖已有文件(准备):
    with ThreadPoolExecutor(max_workers=5) as 线程:
        目录 = list(线程.map(lambda _: ai.下载语音模型(), range(5)))
    assert len(set(目录)) == 1
    文件 = 目录[0] / "model.int8.onnx"
    文件.write_bytes(b"xxxx")
    with pytest.raises(OSError, match="校验"):
        ai.离线语音识别()
    assert 文件.read_bytes() == b"xxxx"
    准备.请求.assert_called_once()
    准备.工厂.from_paraformer.assert_not_called()
