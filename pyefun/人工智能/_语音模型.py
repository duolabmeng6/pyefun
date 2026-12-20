"""离线语音模型清单、文件约定和 sherpa-onnx 适配。"""

import os
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any, NamedTuple


class _模型包(NamedTuple):
    目录名: str
    厂商: str
    引擎: str
    适用场景: str
    建议内存: int
    字节数: int
    解压字节数: int
    摘要: str
    文件: tuple[str, ...] = ("tokens.txt", "model.int8.onnx")

    @property
    def 下载地址(self) -> str:
        return f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{self.目录名}.tar.bz2"


# 固定上游版本、字节数和 SHA-256。升级时要用实际模型复查文件清单和内存。
_预设 = {
    "paraformer-zh": _模型包(
        "sherpa-onnx-paraformer-zh-small-2024-03-09",
        "阿里巴巴 / FunASR",
        "paraformer",
        "中文轻量版",
        512,
        77_920_048,
        81_904_027,
        "da92b3db5218c5be53aad53e57d1b6e63e7fc98a0e054fbdd6dbe18e9c6b1450",
    ),
    "paraformer-chuan": _模型包(
        "sherpa-onnx-paraformer-zh-int8-2025-10-07",
        "西工大 ASLP",
        "paraformer",
        "四川话",
        1024,
        228_262_632,
        238_505_685,
        "a071ee5419e14adb34d7f970ab98105a45e6608018b168f023ca2e4810744abe",
    ),
    "sensevoice": _模型包(
        "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17",
        "阿里巴巴",
        "sense_voice",
        "中英日韩粤",
        1024,
        163_002_883,
        239_549_735,
        "7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e",
    ),
    "sensevoice-yue": _模型包(
        "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09",
        "西工大 ASLP",
        "sense_voice",
        "粤语优化版",
        1024,
        165_783_878,
        237_431_441,
        "7305f7905bfcf77fa0b39388a313f3da35c68d971661a65475b56fb2162c8e63",
    ),
    "sensevoice-nano": _模型包(
        "sherpa-onnx-sense-voice-funasr-nano-int8-2025-12-17",
        "阿里巴巴",
        "sense_voice",
        "Fun-ASR-Nano 编码器，中文和方言",
        1024,
        187_693_225,
        264_471_717,
        "257936ea9a64cbe33200274e6367fc26d373ff6ca58b996b15108ffd6b9f6148",
    ),
    "qwen3-asr": _模型包(
        "sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25",
        "阿里巴巴",
        "qwen3_asr",
        "千问 0.6B，中文、方言和多语言",
        4096,
        878_702_423,
        987_015_347,
        "393f8a14e2f5fb96746aaab342997a40641001fbd5bf9592a080a8329178ee96",
        (
            "conv_frontend.onnx",
            "encoder.int8.onnx",
            "decoder.int8.onnx",
            "tokenizer/vocab.json",
            "tokenizer/merges.txt",
            "tokenizer/tokenizer_config.json",
        ),
    ),
    "funasr-nano": _模型包(
        "sherpa-onnx-funasr-nano-int8-2025-12-30",
        "阿里巴巴",
        "funasr_nano",
        "Fun-ASR-Nano 完整版，中英日和中文方言",
        4096,
        841_730_611,
        1_010_070_962,
        "eb43d7ccc2e86b243f6a03b7df361033dda66db9523d1a92bf6aca2b50c9476b",
        (
            "encoder_adaptor.int8.onnx",
            "llm.int8.onnx",
            "embedding.int8.onnx",
            "Qwen3-0.6B/vocab.json",
            "Qwen3-0.6B/merges.txt",
            "Qwen3-0.6B/tokenizer.json",
        ),
    ),
    "fireredasr2-ctc": _模型包(
        "sherpa-onnx-fire-red-asr2-ctc-zh_en-int8-2026-02-25",
        "小红书",
        "fire_red_asr_ctc",
        "中英混读、中文口音，CTC 版",
        2048,
        520_516_278,
        775_940_592,
        "1da8b737ecc5e29f36759a4460c754863e7c919a4ba325aea187331fbfc83274",
    ),
    "fireredasr2": _模型包(
        "sherpa-onnx-fire-red-asr2-zh_en-int8-2026-02-26",
        "小红书",
        "fire_red_asr",
        "中英混读、中文口音，AED 版",
        4096,
        838_589_068,
        1_234_657_933,
        "43015b3f1643a5688b4821e8ed323473d38b798c4ec291471fe00df1bcfc4f1c",
        ("tokens.txt", "encoder.int8.onnx", "decoder.int8.onnx"),
    ),
    "telespeech": _模型包(
        "sherpa-onnx-telespeech-ctc-zh-2024-06-04",
        "中国电信",
        "telespeech_ctc",
        "星辰多方言，商用需申请",
        5120,
        569_846_066,
        1_271_372_580,
        "3fa1fe22defe0bf96ad2347e46abf30541940b25b1301d92cd9a30f6ba14fd57",
        ("tokens.txt", "model.onnx"),
    ),
    "dolphin": _模型包(
        "sherpa-onnx-dolphin-small-ctc-multi-lang-int8-2025-04-02",
        "海天瑞声 / 清华大学",
        "dolphin_ctc",
        "中文和亚洲多语言，CTC 版",
        1536,
        191_534_345,
        250_163_616,
        "7346b00ffe42396fff5c96d11892f0d4d72ac11418d47c5a8ada2b0f6ac8d27b",
    ),
    "wenet-yue": _模型包(
        "sherpa-onnx-wenetspeech-yue-u2pp-conformer-ctc-zh-en-cantonese-int8-2025-09-10",
        "西工大 ASLP",
        "wenet_ctc",
        "粤语口语、中英夹杂",
        1024,
        117_203_117,
        134_783_861,
        "8636295785a43538a1b4620f167bcb89c10ce5ebdcee61c72a388738b783f992",
    ),
    "wenet-wu": _模型包(
        "sherpa-onnx-wenetspeech-wu-u2pp-conformer-ctc-zh-int8-2026-02-03",
        "西工大 ASLP",
        "wenet_ctc",
        "吴语、上海话",
        1024,
        116_168_264,
        133_352_039,
        "404d72ef1f229fe51d3043ecc2d2ded4abb9cef02234175aee97ae047e52c831",
    ),
    "x-asr": _模型包(
        "sherpa-onnx-x-asr-zipformer-transducer-zh-en-punct-int8-2026-06-03",
        "X-ASR 团队",
        "transducer",
        "中英混读，带标点",
        1024,
        136_396_739,
        174_965_025,
        "5d02c36d7b44e886b7c8f0d8e051f8713acab96c264bb6ef9e718be39a6a2224",
        (
            "tokens.txt",
            "encoder-epoch-99-avg-1.int8.onnx",
            "decoder-epoch-99-avg-1.onnx",
            "joiner-epoch-99-avg-1.int8.onnx",
        ),
    ),
    "zipformer-small": _模型包(
        "sherpa-onnx-zipformer-ctc-small-zh-int8-2025-07-16",
        "k2-fsa",
        "zipformer_ctc",
        "小体积中文转写",
        1024,
        50_536_402,
        62_680_226,
        "6a71c0cc442ba85ac1455ca23e4561e2a1ef18e55269a184a649d54e9cd0524c",
    ),
    "whisper-tiny": _模型包(
        "sherpa-onnx-whisper-tiny",
        "OpenAI",
        "whisper",
        "多语言轻量版",
        768,
        116_204_861,
        103_609_903,
        "c46116994e539aa165266d96b325252728429c12535eb9d8b6a2b10f129e66b1",
        ("tiny-tokens.txt", "tiny-encoder.int8.onnx", "tiny-decoder.int8.onnx"),
    ),
    "whisper-base": _模型包(
        "sherpa-onnx-whisper-base",
        "OpenAI",
        "whisper",
        "多语言基础版",
        1024,
        207_557_382,
        160_609_290,
        "911b2083efd7c0dca2ac3b358b75222660dc09fb716d64fbfc417ba6c99ff3de",
        ("base-tokens.txt", "base-encoder.int8.onnx", "base-decoder.int8.onnx"),
    ),
}

# 两种生成式模型接收自然语言提示，所需的语种名称不同。
_千问语言 = {
    "zh": "Chinese",
    "en": "English",
    "yue": "Cantonese",
    "ja": "Japanese",
    "ko": "Korean",
    "ar": "Arabic",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "pt": "Portuguese",
    "id": "Indonesian",
    "it": "Italian",
    "ru": "Russian",
    "th": "Thai",
    "vi": "Vietnamese",
    "tr": "Turkish",
    "hi": "Hindi",
    "ms": "Malay",
    "nl": "Dutch",
    "sv": "Swedish",
    "da": "Danish",
    "fi": "Finnish",
    "pl": "Polish",
    "cs": "Czech",
    "fil": "Filipino",
    "fa": "Persian",
    "el": "Greek",
    "hu": "Hungarian",
    "mk": "Macedonian",
    "ro": "Romanian",
}
_提示语言 = {
    "qwen3_asr": _千问语言,
    "funasr_nano": {"zh": "中文", "en": "英文", "ja": "日文", "yue": "粤语"},
}
_语言 = {
    "paraformer": {"auto", "zh"},
    "sense_voice": {"auto", "zh", "en", "ja", "ko", "yue"},
    "whisper": set(
        (
            "auto en zh de es ru ko fr ja pt tr pl ca nl ar sv it id hi fi vi he uk el ms cs ro da hu "
            "ta no th ur hr bg lt la mi ml cy sk te fa lv bn sr az sl kn et mk br eu is hy ne mn bs kk "
            "sq sw gl mr pa si km sn yo so af oc ka be tg sd gu am yi lo uz fo ht ps tk nn mt sa lb my "
            "bo tl mg as tt haw ln ha ba jw su"
        ).split()
    ),
}


def _模型列表(厂商: str) -> list[dict[str, str | int]]:
    筛选词 = 厂商.strip().casefold()
    return [
        {
            "模型": 名称,
            "厂商": 配置.厂商,
            "适用场景": 配置.适用场景,
            "支持热词": 配置.引擎 in _提示语言,
            "建议内存MiB": 配置.建议内存,
            "目录名": 配置.目录名,
            "下载地址": 配置.下载地址,
            "下载字节数": 配置.字节数,
            "解压字节数": 配置.解压字节数,
            "SHA256": 配置.摘要,
        }
        for 名称, 配置 in _预设.items()
        if 筛选词 in 配置.厂商.casefold()
    ]


def _取配置(模型: str) -> _模型包:
    if 模型 not in _预设:
        raise ValueError("未知模型，请用取语音模型列表() 查看可用名称")
    return _预设[模型]


def _模型路径(配置: _模型包, 模型目录: str | Path | None, *, 兼容平铺: bool = False) -> Path:
    if 模型目录 is None:
        缓存 = os.environ.get("PYEFUN_ASR_CACHE")
        根 = Path(缓存).expanduser() if 缓存 else Path.home() / ".cache" / "pyefun" / "asr"
        return 根.absolute() / 配置.目录名
    根 = Path(模型目录).absolute()
    子目录 = 根 / 配置.目录名
    if 子目录.is_dir():
        return 子目录
    if 根.name.startswith("sherpa-onnx-"):
        if 根.name != 配置.目录名:
            raise ValueError(f"模型与目录名不一致，应使用 {配置.目录名}")
        return 根
    # 仅在用户明确加载本地目录时兼容改名的模型，避免下载时误用同名的其他权重。
    if 兼容平铺 and any((根 / 名称).is_file() for 名称 in 配置.文件):
        return 根
    return 子目录


def _整理热词(热词: Sequence[str] | None) -> str:
    if 热词 is None:
        return ""
    if isinstance(热词, str):
        热词 = [热词]
    if not isinstance(热词, Sequence) or isinstance(热词, (bytes, bytearray)):
        raise TypeError("热词须为字符串或字符串序列")
    词表: dict[str, None] = {}
    for 项 in 热词:
        if not isinstance(项, str):
            raise TypeError("每个热词都须为字符串")
        for 词 in re.split(r"[,，;；\r\n]", 项):
            词 = 词.strip()
            if not 词:
                continue
            if not 词.isprintable():
                raise ValueError("热词不能含控制字符")
            词表[词] = None
    内容 = ",".join(词表)
    # 生成式模型的音频和文字共享有限的上下文，限制提示长度以保留转写空间。
    if len(内容.encode("utf-8")) > 128:
        raise ValueError("热词合计最多 128 个 UTF-8 字节，含分隔逗号")
    return 内容


def _流选项(模型: str, 引擎: str, 语言: str, 热词: Sequence[str] | None) -> dict[str, str]:
    选项 = {}
    if 词表 := _整理热词(热词):
        if 引擎 not in _提示语言:
            raise ValueError(f"{模型} 不支持热词，可选 qwen3-asr 或 funasr-nano")
        选项["hotwords"] = 词表
    if 语言 != "auto":
        if 提示 := _提示语言.get(引擎, {}).get(语言):
            选项["language"] = 提示
        elif 语言 not in _语言.get(引擎, set()):
            raise ValueError(f"{模型} 不支持所选语言，可传 auto 使用默认识别方式")
    if 引擎 == "fire_red_asr":
        # AED 默认每秒最多输出 8 个词元，语速快时会截掉后半句话。
        选项["max_token_per_second"] = "16"
    return 选项


def _模型参数(配置: _模型包, 目录: Path, 语言: str) -> dict[str, Any]:
    文件 = [str(目录 / 名称) for 名称 in 配置.文件]
    if 配置.引擎 in {"qwen3_asr", "funasr_nano"}:
        # 前三个文件是推理权重，分词器加载剩余文件所在的目录。
        分词器 = str(Path(文件[3]).parent)
        if 配置.引擎 == "qwen3_asr":
            return dict(
                conv_frontend=文件[0],
                encoder=文件[1],
                decoder=文件[2],
                tokenizer=分词器,
                max_new_tokens=256,
            )
        return dict(
            encoder_adaptor=文件[0],
            llm=文件[1],
            embedding=文件[2],
            tokenizer=分词器,
            max_new_tokens=512,
        )
    if 配置.引擎 == "paraformer":
        return {"tokens": 文件[0], "paraformer": 文件[1]}
    if 配置.引擎 in {"whisper", "fire_red_asr", "transducer"}:
        参数: dict[str, Any] = {"tokens": 文件[0], "encoder": 文件[1], "decoder": 文件[2]}
        if 配置.引擎 == "whisper":
            参数.update(enable_segment_timestamps=True, language="" if 语言 == "auto" else 语言)
        if 配置.引擎 == "transducer":
            参数["joiner"] = 文件[3]
        return 参数
    # SenseVoice 和各类单文件 CTC 共用同一组路径参数。
    参数 = {"tokens": 文件[0], "model": 文件[1]}
    if 配置.引擎 == "sense_voice":
        参数.update(language=语言, use_itn=True)
    return 参数


def _加载模型(
    模型目录: str | Path | None,
    模型: str,
    语言: str,
    线程数: int,
    自动下载: bool | None,
    热词: Sequence[str] | None,
) -> tuple[Any, dict[str, str]]:
    from ._语音下载 import _安装, _检查本地

    配置 = _取配置(模型)
    if type(线程数) is not int or 线程数 < 1:
        raise ValueError("线程数必须是正整数")
    选项 = _流选项(模型, 配置.引擎, 语言, 热词)
    if 自动下载 is None:
        自动下载 = 模型目录 is None
    if not isinstance(自动下载, bool):
        raise TypeError("自动下载须为布尔值或 None")
    目录 = _模型路径(配置, 模型目录, 兼容平铺=not 自动下载)
    if not 自动下载:
        _检查本地(目录, 配置)
    try:
        from sherpa_onnx import OfflineRecognizer
    except ModuleNotFoundError as 错误:
        if 错误.name != "sherpa_onnx":
            raise
        raise ModuleNotFoundError("离线识别需要安装 pyefun[asr]") from 错误
    if 自动下载:
        _安装(配置, 目录)
    # 入口仅取自内置清单。
    创建 = getattr(OfflineRecognizer, f"from_{配置.引擎}")
    参数 = _模型参数(配置, 目录, 语言)
    return 创建(num_threads=线程数, provider="cpu", **参数), 选项
