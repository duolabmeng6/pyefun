"""只从已解压的本地目录加载 sherpa-onnx 预训练模型，不自动下载任何文件。"""

from pathlib import Path
from typing import Any

_地址 = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
# 标识映射到上游目录、适用场景和建议给单个识别进程预留的内存（MiB）。
_预设 = {
    "paraformer-zh": ("paraformer-zh-small-2024-03-09", "中文轻量版", 512),
    "paraformer-chuan": ("paraformer-zh-int8-2025-10-07", "四川话", 1024),
    "sensevoice": ("sense-voice-zh-en-ja-ko-yue-int8-2024-07-17", "中英日韩粤", 1024),
    "sensevoice-yue": ("sense-voice-zh-en-ja-ko-yue-int8-2025-09-09", "粤语优化版", 1024),
    "whisper-tiny": ("whisper-tiny", "多语言轻量版", 768),
    "whisper-base": ("whisper-base", "多语言基础版", 1024),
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
            "适用场景": 场景,
            "建议内存MiB": 内存,
            "目录名": f"sherpa-onnx-{目录}",
            "下载地址": f"{_地址}sherpa-onnx-{目录}.tar.bz2",
        }
        for 名称, (目录, 场景, 内存) in _预设.items()
    ]


def _加载模型(目录: Path, 模型: str, 语言: str, 线程数: int) -> Any:
    if 模型 not in _预设:
        raise ValueError("未知模型，请用取语音模型列表() 查看可用名称")
    if type(线程数) is not int or 线程数 < 1:
        raise ValueError("线程数必须是正整数")
    系列 = 模型.partition("-")[0]
    if 语言 not in _语言[系列]:
        raise ValueError(f"{模型} 不支持所选语言，可传 auto 使用默认识别方式")
    目录名 = "sherpa-onnx-" + _预设[模型][0]
    if (目录 / 目录名).is_dir():
        目录 = 目录 / 目录名
    elif 目录.name.startswith("sherpa-onnx-") and 目录.name != 目录名:
        raise ValueError(f"模型与目录名不一致，{模型} 对应 {目录名}")

    def 文件(名称: str) -> str:
        路径 = 目录 / 名称
        if not 路径.is_file() or not 路径.stat().st_size:
            raise FileNotFoundError(f"缺少本地模型文件 {路径}，请先下载并解压 {目录名}")
        return str(路径)

    参数: dict[str, Any] = {"num_threads": 线程数, "provider": "cpu"}
    if 系列 == "whisper":
        前缀 = 模型.removeprefix("whisper-")
        参数.update(
            tokens=文件(f"{前缀}-tokens.txt"),
            encoder=文件(f"{前缀}-encoder.int8.onnx"),
            decoder=文件(f"{前缀}-decoder.int8.onnx"),
            enable_segment_timestamps=True,
            language="" if 语言 == "auto" else 语言,
        )
    else:
        参数["tokens"] = 文件("tokens.txt")
        路径 = 文件("model.int8.onnx")
        if 系列 == "sensevoice":
            参数.update(model=路径, language=语言, use_itn=True)
        else:
            参数["paraformer"] = 路径
    try:
        from sherpa_onnx import OfflineRecognizer
    except ModuleNotFoundError as 错误:
        if 错误.name != "sherpa_onnx":
            raise
        raise ModuleNotFoundError("离线识别需要安装 pyefun[asr]") from 错误
    if 系列 == "whisper":
        return OfflineRecognizer.from_whisper(**参数)
    if 系列 == "sensevoice":
        return OfflineRecognizer.from_sense_voice(**参数)
    return OfflineRecognizer.from_paraformer(**参数)
