"""离线语音模型清单、文件约定和 sherpa-onnx 适配。"""

import os
from pathlib import Path
from typing import Any, NamedTuple


class _模型包(NamedTuple):
    目录名: str
    适用场景: str
    建议内存: int
    字节数: int
    摘要: str
    文件: tuple[str, ...] = ("tokens.txt", "model.int8.onnx")

    @property
    def 下载地址(self) -> str:
        return f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{self.目录名}.tar.bz2"


# 固定上游版本、字节数和 SHA-256。升级时要用实际模型复查文件清单和内存。
_预设 = {
    "paraformer-zh": _模型包(
        "sherpa-onnx-paraformer-zh-small-2024-03-09",
        "中文轻量版",
        512,
        77920048,
        "da92b3db5218c5be53aad53e57d1b6e63e7fc98a0e054fbdd6dbe18e9c6b1450",
    ),
    "paraformer-chuan": _模型包(
        "sherpa-onnx-paraformer-zh-int8-2025-10-07",
        "四川话",
        1024,
        228262632,
        "a071ee5419e14adb34d7f970ab98105a45e6608018b168f023ca2e4810744abe",
    ),
    "sensevoice": _模型包(
        "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17",
        "中英日韩粤",
        1024,
        163002883,
        "7d1efa2138a65b0b488df37f8b89e3d91a60676e416f515b952358d83dfd347e",
    ),
    "sensevoice-yue": _模型包(
        "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09",
        "粤语优化版",
        1024,
        165783878,
        "7305f7905bfcf77fa0b39388a313f3da35c68d971661a65475b56fb2162c8e63",
    ),
    "whisper-tiny": _模型包(
        "sherpa-onnx-whisper-tiny",
        "多语言轻量版",
        768,
        116204861,
        "c46116994e539aa165266d96b325252728429c12535eb9d8b6a2b10f129e66b1",
        ("tiny-tokens.txt", "tiny-encoder.int8.onnx", "tiny-decoder.int8.onnx"),
    ),
    "whisper-base": _模型包(
        "sherpa-onnx-whisper-base",
        "多语言基础版",
        1024,
        207557382,
        "911b2083efd7c0dca2ac3b358b75222660dc09fb716d64fbfc417ba6c99ff3de",
        ("base-tokens.txt", "base-encoder.int8.onnx", "base-decoder.int8.onnx"),
    ),
}

_语言 = {
    "paraformer": {"auto", "zh"},
    "sensevoice": {"auto", "zh", "en", "ja", "ko", "yue"},
    "whisper": set(
        (
            "auto en zh de es ru ko fr ja pt tr pl ca nl ar sv it id hi fi vi he uk el ms cs ro da hu "
            "ta no th ur hr bg lt la mi ml cy sk te fa lv bn sr az sl kn et mk br eu is hy ne mn bs kk "
            "sq sw gl mr pa si km sn yo so af oc ka be tg sd gu am yi lo uz fo ht ps tk nn mt sa lb my "
            "bo tl mg as tt haw ln ha ba jw su"
        ).split()
    ),
}


def _模型列表() -> list[dict[str, str | int]]:
    return [
        {
            "模型": 名称,
            "适用场景": 配置.适用场景,
            "建议内存MiB": 配置.建议内存,
            "目录名": 配置.目录名,
            "下载地址": 配置.下载地址,
            "下载字节数": 配置.字节数,
            "SHA256": 配置.摘要,
        }
        for 名称, 配置 in _预设.items()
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


def _加载模型(
    模型目录: str | Path | None, 模型: str, 语言: str, 线程数: int, 自动下载: bool | None
) -> Any:
    from ._语音下载 import _安装, _检查本地

    配置 = _取配置(模型)
    if type(线程数) is not int or 线程数 < 1:
        raise ValueError("线程数必须是正整数")
    系列 = 模型.partition("-")[0]
    if 语言 not in _语言[系列]:
        raise ValueError(f"{模型} 不支持所选语言，可传 auto 使用默认识别方式")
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
    参数: dict[str, Any] = {"num_threads": 线程数, "provider": "cpu"}
    文件 = [str(目录 / 名称) for 名称 in 配置.文件]
    if 系列 == "whisper":
        return OfflineRecognizer.from_whisper(
            tokens=文件[0],
            encoder=文件[1],
            decoder=文件[2],
            enable_segment_timestamps=True,
            language="" if 语言 == "auto" else 语言,
            **参数,
        )
    if 系列 == "sensevoice":
        return OfflineRecognizer.from_sense_voice(
            tokens=文件[0], model=文件[1], language=语言, use_itn=True, **参数
        )
    return OfflineRecognizer.from_paraformer(tokens=文件[0], paraformer=文件[1], **参数)
