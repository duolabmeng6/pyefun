"""按固定帧长读取本地声音，按停顿分段，时间始终用原录音的采样位置计算。"""

import subprocess
import sys
import wave
from array import array
from collections.abc import Generator
from contextlib import closing
from pathlib import Path

_采样率 = 16000
_帧长 = _采样率 // 50  # 每帧 20 毫秒
_最短发声 = 4 * _帧长  # 排除开关录音时的孤立短响


def _读取帧(路径: Path) -> Generator[bytes, None, None]:
    if not 路径.is_file():
        raise FileNotFoundError(f"找不到本地录音 {路径}")
    if 路径.suffix.lower() == ".wav":
        try:
            录音 = wave.open(str(路径), "rb")
        except (wave.Error, EOFError):
            pass  # 浮点 WAV 等格式交给 FFmpeg
        else:
            with 录音:
                if 录音.getparams()[:3] == (1, 2, _采样率):
                    while 数据 := 录音.readframes(_帧长):
                        yield 数据
                    if 录音.tell() < 录音.getnframes():
                        raise ValueError("WAV 文件不完整")
                    return

    from ..ffmpeg.ffmpeg import _查找ffmpeg

    命令 = [
        _查找ffmpeg(),
        "-nostdin",
        "-v",
        "error",
        "-protocol_whitelist",
        "file",
        "-i",
        str(路径),
        "-map",
        "0:a:0",
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(_采样率),
        "-f",
        "s16le",
        "pipe:1",
    ]
    with subprocess.Popen(命令, stdout=subprocess.PIPE) as 解码:
        try:
            assert 解码.stdout is not None
            while 数据 := 解码.stdout.read(_帧长 * 2):
                yield 数据
            if 解码.wait():
                raise subprocess.CalledProcessError(解码.returncode, 命令)
        finally:
            if 解码.poll() is None:
                解码.kill()


def _分段(
    文件: str | Path, 分段秒数: int, 静音阈值: int
) -> Generator[tuple[int, array], None, None]:
    """只缓存一段。保留开头 200 毫秒，连续安静 500 毫秒后结束当前段。"""
    位置 = 安静 = 0
    缓冲 = array("h")
    有声 = 0
    with closing(_读取帧(Path(文件).absolute())) as 各帧:
        for 数据 in 各帧:
            帧 = array("h", 数据)
            if sys.byteorder != "little":
                帧.byteswap()
            位置 += len(帧)
            缓冲.extend(帧)
            if max(帧) > 静音阈值 or min(帧) < -静音阈值:
                有声 += len(帧)
                安静 = 0
            elif not 有声:
                del 缓冲[: -(_采样率 // 5)]
                continue
            else:
                安静 += len(帧)
            if 安静 >= _采样率 // 2 or len(缓冲) >= 分段秒数 * _采样率:
                if 有声 >= _最短发声:
                    yield 位置 - len(缓冲), 缓冲
                缓冲 = array("h")
                有声 = 0
    if 有声 >= _最短发声:
        yield 位置 - len(缓冲), 缓冲
