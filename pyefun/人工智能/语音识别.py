"""使用本地模型识别音频，按录音时间生成文字和字幕。

识别需选装 `pyefun[asr]`。省略模型目录时首次使用会下载模型，录音始终在本机处理。
16 kHz 单声道 16 位 PCM WAV 可直接读取，
其他本地媒体格式还需要系统 ffmpeg 或 `pyefun[video]`。仅读取第一条音轨。
"""

import math
from array import array
from collections.abc import Callable, Iterator, Sequence
from contextlib import closing
from pathlib import Path
from typing import Any

from ._语音分段 import _分段, _采样率
from ._语音模型 import _加载模型, _取配置, _模型列表, _模型路径
from .字幕 import 字幕片段, 生成字幕


def 取语音模型列表(厂商: str = "") -> list[dict[str, str | int]]:
    """列出可选的离线语音识别模型及下载地址。查看列表只需基础包。

    Args:
        厂商: 按厂商或团队名称的一部分筛选，忽略英文大小写。默认列出全部。

    Returns:
        每项含模型、厂商、适用场景、支持热词、建议内存MiB、目录名、下载地址、
        下载字节数、解压字节数和 SHA256。解压字节数只统计自动安装时保留的模型文件。
        内存为单进程预留建议，实际占用随设备、录音时长和线程数变化。
        不会探测硬件或下载模型。

    Examples:
        from pyefun.人工智能 import 取语音模型列表

        可选模型 = 取语音模型列表()
        assert any(项["模型"] == "paraformer-zh" for 项 in 可选模型)
        assert any(项["模型"] == "fireredasr2" for 项 in 取语音模型列表("小红书"))
    """
    return _模型列表(厂商)


def 下载语音模型(
    模型: str = "paraformer-zh",
    模型目录: str | Path | None = None,
    *,
    进度回调: Callable[[int, int], None] | None = None,
) -> Path:
    """提前下载一个离线识别模型。只需基础包，已有完整模型时直接返回。

    接收中途断网时，在本次调用中尝试续传一次。镜像不支持续传时重新接收完整包。

    Args:
        模型: `取语音模型列表()` 中的名称，默认下载轻量中文模型。
        模型目录: 存放各模型的父目录。默认使用 `~/.cache/pyefun/asr`，
            可通过环境变量 `PYEFUN_ASR_CACHE` 更改。
        进度回调: 下载进度增加时调用，依次传入已下载字节数、总字节数。
            重试时不会重复计算相同的字节。回调抛出异常会终止下载。

    Returns:
        可传给 `离线语音识别` 的模型目录绝对路径。校验通过后只解压推理所需文件。

    Raises:
        ValueError: 模型名称或镜像配置无效。
        TypeError: 进度回调无法调用。
        OSError: 缓存空间不足或下载、校验、保存失败。已有文件保持不变。
    """
    from ._语音下载 import _安装

    if 进度回调 is not None and not callable(进度回调):
        raise TypeError("进度回调须为可调用对象")
    配置 = _取配置(模型)
    return _安装(配置, _模型路径(配置, 模型目录), 进度回调)


def _时间轴(结果: Any, 起点: float, 终点: float) -> Iterator[字幕片段]:
    """有效的模型时间戳优先。缺失或不完整时保留整段文字与实际声音区间。"""
    文本 = getattr(结果, "segment_texts", ())
    开始 = getattr(结果, "segment_timestamps", ())
    时长表 = getattr(结果, "segment_durations", ())
    if 文本 and len(文本) == len(开始) == len(时长表):
        各段 = []
        上次 = 0.0
        for 字幕, 秒, 长度 in zip(文本, 开始, 时长表):
            结束 = min(终点, 起点 + (秒 + 长度))
            if (
                not math.isfinite(秒 + 长度)
                or 秒 < 上次
                or 结束 - (起点 + 秒) < 0.001
                or not 字幕.strip()
            ):
                break
            各段.append(字幕片段(起点 + 秒, 结束, 字幕.strip()))
            上次 = 秒
        else:
            yield from 各段
            return
    if 结果.text.strip():
        yield 字幕片段(起点, 终点, 结果.text.strip())


class 离线语音识别:
    """在 CPU 上载入一次本地模型，多次调用识别、转文字或转字幕。"""

    def __init__(
        self,
        模型目录: str | Path | None = None,
        *,
        模型: str = "paraformer-zh",
        语言: str = "auto",
        线程数: int = 2,
        分段秒数: int = 15,
        静音阈值: int = 100,
        自动下载: bool | None = None,
        热词: Sequence[str] | None = None,
    ):
        """检查本地模型文件并创建识别器。

        Args:
            模型目录: 已解压的模型目录或其父目录。省略时使用本机模型缓存。
            模型: `取语音模型列表()` 中的模型名称。默认用轻量中文模型。
            语言: 所有模型都可用默认值 auto。Paraformer 可传 zh，SenseVoice 可指定
                zh、en、ja、ko、yue，Fun-ASR-Nano 完整版可指定 zh、en、ja、yue。
                千问和 Whisper 可指定各自支持的语言代码。其他模型只接受 auto。
            线程数: 推理使用的 CPU 线程数，至少为 1。
            分段秒数: 每段最多处理的整数秒数，范围 1 至 28。连续语音到达上限会断开。
                qwen3-asr 和 funasr-nano 为文字输出预留上下文，每段最多 12 秒。
            静音阈值: 16 位采样值的绝对值上限，范围 0 至 32767。
                连续 0.5 秒未超过此值时结束当前段，调低可保留较轻的声音。
                一段内有声帧合计不足 80 毫秒会被忽略。
            自动下载: 默认只在省略模型目录且缓存缺失时下载。False 禁止下载，
                True 允许下载到指定目录。只会下载模型，不会发送录音。
            热词: 帮助识别人名和术语。仅 qwen3-asr 和 funasr-nano 支持。
                可传字符串列表或逗号分隔的文本，去重后含分隔符最多 128 个 UTF-8 字节。

        Raises:
            ValueError: 不支持的模型、语言、热词或超出范围的参数。
            TypeError: 热词或自动下载的类型错误。
            FileNotFoundError: 缺少本地模型文件。
            OSError: 下载或校验失败。
            ModuleNotFoundError: 未安装 asr 扩展。
        """
        if type(分段秒数) is not int or not 1 <= 分段秒数 <= 28:
            raise ValueError("分段秒数须为 1 至 28 的整数")
        if type(静音阈值) is not int or not 0 <= 静音阈值 <= 32767:
            raise ValueError("静音阈值须为 0 至 32767 的整数")
        self._引擎, self._流选项 = _加载模型(模型目录, 模型, 语言, 线程数, 自动下载, 热词)
        # 两个生成式模型的声音、提示和转写共用上下文。过长的快句可能漏识别末尾。
        self._分段秒数 = min(分段秒数, 12) if 模型 in {"qwen3-asr", "funasr-nano"} else 分段秒数
        self._静音阈值 = 静音阈值

    def _迭代(self, 音频文件: str | Path) -> Iterator[字幕片段]:
        with closing(_分段(音频文件, self._分段秒数, self._静音阈值)) as 各段:
            for 位置, 采样 in 各段:
                声音 = array("f", (值 / 32768 for 值 in 采样))
                流 = self._引擎.create_stream()
                for 键, 值 in self._流选项.items():
                    流.set_option(键, 值)
                流.accept_waveform(_采样率, 声音)
                self._引擎.decode_stream(流)
                yield from _时间轴(流.result, 位置 / _采样率, (位置 + len(采样)) / _采样率)

    def 识别(self, 音频文件: str | Path) -> list[字幕片段]:
        """取每段的起止时间和识别结果，方便校订文字后调用 `生成字幕`。

        Args:
            音频文件: 本地录音或包含音轨的视频路径。

        Returns:
            按开始时间排列的字幕片段，单位为秒。优先用模型的句段时间戳，
            缺失时使用按停顿和时长切分的区间。纯静音返回空列表。
        """
        return list(self._迭代(音频文件))

    def 转文字(self, 音频文件: str | Path) -> str:
        """用当前模型将录音转成纯文本。

        Args:
            音频文件: 本地音频或视频路径。

        Returns:
            各段之间用换行分隔的识别文本。没有识别结果时返回空字符串。
        """
        return "\n".join(段.文本 for 段 in self._迭代(音频文件))

    def 转字幕(
        self, 音频文件: str | Path, 保存地址: str | Path | None = None, *, 格式: str | None = None
    ) -> str:
        """用当前模型将录音转为带时间轴的字幕。

        Args:
            音频文件: 本地音频或视频路径。
            保存地址: 可选的新字幕文件路径，父目录须已存在。
            格式: srt 或 vtt，默认按文件扩展名选择。没有保存地址时默认 srt。

        Returns:
            完整字幕文本。已有同名文件时抛出 FileExistsError。
        """
        return 生成字幕(self._迭代(音频文件), 保存地址, 格式=格式)


def _单次识别(
    音频文件: str | Path,
    模型目录: str | Path | None,
    模型: str,
    语言: str,
    线程数: int,
    自动下载: bool | None,
    热词: Sequence[str] | None,
) -> Iterator[字幕片段]:
    # 延迟到字幕目标检查通过后才加载模型，避免为无效输入下载大文件。
    if not Path(音频文件).is_file():
        raise FileNotFoundError(f"找不到本地录音 {音频文件}")
    识别器 = 离线语音识别(
        模型目录, 模型=模型, 语言=语言, 线程数=线程数, 自动下载=自动下载, 热词=热词
    )
    yield from 识别器._迭代(音频文件)


def 语音转文字(
    音频文件: str | Path,
    模型目录: str | Path | None = None,
    *,
    模型: str = "paraformer-zh",
    语言: str = "auto",
    线程数: int = 2,
    自动下载: bool | None = None,
    热词: Sequence[str] | None = None,
) -> str:
    """一次性离线转写。批量处理可创建 `离线语音识别` 实例复用模型。

    Args:
        音频文件: 本地音频或视频路径。
        模型目录: 已解压的模型目录或其父目录。省略时使用本机模型缓存。
        模型: `取语音模型列表()` 中的名称，默认使用轻量中文模型。
        语言: 默认 auto，也可指定模型支持的语言代码，例如 zh。
        线程数: 推理使用的 CPU 线程数，至少为 1。
        自动下载: 默认只在省略模型目录且缺少模型时下载。传 False 严格离线，True 允许下载到指定目录。
        热词: 传字符串列表或逗号分隔的文本。仅 qwen3-asr 和 funasr-nano 支持，最多 128 个 UTF-8 字节。

    Returns:
        按段换行的识别文本，没有识别结果时返回空字符串。
    """
    片段 = _单次识别(音频文件, 模型目录, 模型, 语言, 线程数, 自动下载, 热词)
    return "\n".join(段.文本 for 段 in 片段)


def 语音转字幕(
    音频文件: str | Path,
    模型目录: str | Path | None = None,
    保存地址: str | Path | None = None,
    *,
    模型: str = "paraformer-zh",
    语言: str = "auto",
    线程数: int = 2,
    格式: str | None = None,
    自动下载: bool | None = None,
    热词: Sequence[str] | None = None,
) -> str:
    """一次性离线生成字幕。`音频转字幕` 是同一函数的别名。

    Args:
        音频文件: 本地音频或视频路径。
        模型目录: 已解压的模型目录或其父目录。省略时使用本机模型缓存。
        保存地址: 可选的新字幕文件路径，父目录须已存在。
        模型: `取语音模型列表()` 中的名称，默认使用轻量中文模型。
        语言: 默认 auto，也可指定模型支持的语言代码，例如 zh。
        线程数: 推理使用的 CPU 线程数，至少为 1。
        格式: srt 或 vtt，默认按文件扩展名选择。没有保存地址时默认 srt。
        自动下载: 默认只在省略模型目录且缺少模型时下载。传 False 严格离线，True 允许下载到指定目录。
        热词: 传字符串列表或逗号分隔的文本。仅 qwen3-asr 和 funasr-nano 支持，最多 128 个 UTF-8 字节。

    Returns:
        带时间轴的字幕文本。写入文件时采用 UTF-8 编码。

    Raises:
        FileExistsError: 目标已存在。
        FileNotFoundError: 缺少音频、模型文件或保存目录。
    """
    片段 = _单次识别(音频文件, 模型目录, 模型, 语言, 线程数, 自动下载, 热词)
    return 生成字幕(片段, 保存地址, 格式=格式)


音频转字幕 = 语音转字幕
