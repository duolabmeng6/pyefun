"""按名称管理 voice_hub 引擎，合成语音字节或保存到新文件。

使用内置的厂商适配需要选装 `pyefun[tts]`。创建引擎和客户端不会发出合成请求。
调用线上引擎会将文本发送给所选厂商，可能计费。请先确认内容和音色的使用授权。
"""

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..核心支持库._安全写入 import _安全新建, _文件路径

_厂商 = {
    "阿里云": "AliyunTTS",
    "cosyvoice": "AliyunCosyVoiceTTS",
    "智谱": "GLMTTS",
    "小米": "MimoTTS",
    "minimax": "MinimaxTTS",
}


def _语音库():
    try:
        import voice_hub
    except ModuleNotFoundError as 错误:
        if 错误.name != "voice_hub":
            raise
        raise ModuleNotFoundError("创建语音引擎或客户端需要安装 pyefun[tts]") from 错误
    return voice_hub


def 创建语音引擎(厂商: str, 密钥: str, **配置: Any) -> Any:
    """创建 voice_hub 的在线合成引擎，具体模型和音色由厂商提供。

    Args:
        厂商: 可选 `阿里云`（Qwen TTS）、`CosyVoice`、`智谱`、`小米` 或 `MiniMax`。
        密钥: 由应用从环境变量等安全位置读取的服务凭据。
        **配置: 直接传给厂商引擎的选项，例如 `voice`、`model`、`timeout`。各家支持的参数不同。

    Returns:
        可直接用作 `文字转语音` 的引擎，也可以注册到语音客户端。

    Raises:
        ValueError: 厂商名不支持或密钥为空。
        ModuleNotFoundError: 未安装 tts 扩展。
    """
    类名 = _厂商.get(厂商.strip().casefold())
    if 类名 is None:
        raise ValueError("可选厂商为阿里云、CosyVoice、智谱、小米、MiniMax")
    if not isinstance(密钥, str) or not 密钥.strip():
        raise ValueError("密钥不能为空")
    return getattr(_语音库(), 类名)(api_key=密钥, **配置)


def 创建语音客户端(音色: Mapping[str, Any], 默认音色: str | None = None) -> Any:
    """将同一家或不同厂商的引擎注册为可按名称选择的音色。

    Args:
        音色: 将自定义名称映射到合成引擎，例如 `{"旁白": 旁白引擎, "提示": 提示引擎}`。
        默认音色: 省略时使用第一个名称。传入时必须对应已注册的音色。

    Returns:
        voice_hub.Client 实例，可传给 `文字转语音`，也可直接调用上游的 `speakers()` 等方法。

    Raises:
        ValueError: 未提供音色、名称为空，或去掉两端空格后名称重复。
        TypeError: 引擎没有可调用的 speak 方法。
        SpeakerNotFoundError: 默认音色没有注册。
        ModuleNotFoundError: 未安装 tts 扩展。
    """
    if not 音色:
        raise ValueError("请至少提供一个音色")
    客户端 = _语音库().Client()
    已注册 = set()
    for 名称, 引擎 in 音色.items():
        名称 = 名称.strip()
        if not 名称 or 名称 in 已注册:
            raise ValueError("音色名称不能为空或重复")
        if not callable(getattr(引擎, "speak", None)):
            raise TypeError("语音引擎需要提供 speak 方法")
        客户端.add_speaker(名称, 引擎)
        已注册.add(名称)
    if 默认音色 is not None:
        客户端.set_default(默认音色.strip())
    return 客户端


def 文字转语音(
    文本: str,
    保存地址: str | Path | None = None,
    *,
    引擎: Any,
    音色: str | None = None,
    **选项: Any,
) -> bytes | Path:
    """合成一次语音。线上引擎会把文本发送给厂商，失败时不自动重试。

    Args:
        文本: 需要合成的非空文本。
        保存地址: 新音频文件路径，父目录须已存在。按原始字节保存，请让扩展名与引擎的输出格式一致。
        引擎: voice_hub 的引擎、Speaker 或 Client。也接受实现 `speak(文本).bytes()` 的自定义引擎。
        音色: 客户端中注册的名称，省略时使用默认音色。厂商音色 ID 请用厂商参数 `voice`。
        **选项: 本次合成的厂商参数，原样传给 `speak`，例如智谱的 `speed`。

    Returns:
        未指定保存地址时返回音频字节，指定时返回新文件的绝对路径。

    Raises:
        ValueError: 文本为空，或引擎没有返回有效的音频字节。
        TypeError: 指定了音色名称但传入的对象没有 speaker 方法。
        SpeakerNotFoundError: 指定的音色未在客户端注册。
        FileExistsError: 保存位置已存在。检查在发出请求前进行。
        FileNotFoundError: 保存目录不存在。
    """
    if not isinstance(文本, str) or not 文本.strip():
        raise ValueError("合成文本不能为空")
    if 音色 is not None:
        if not callable(getattr(引擎, "speaker", None)):
            raise TypeError("按名称选择音色时请传入语音客户端")
        引擎 = 引擎.speaker(音色.strip())

    def 合成() -> bytes:
        数据 = 引擎.speak(文本, **选项).bytes()
        if not isinstance(数据, bytes) or not 数据:
            raise ValueError("合成引擎未返回有效的音频字节")
        return 数据

    if 保存地址 is None:
        return 合成()
    目标 = _文件路径(os.fspath(保存地址)).absolute()
    with _安全新建(目标) as 临时:
        临时.write_bytes(合成())
    return 目标
