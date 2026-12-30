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
_帧字节 = _帧长 * 2
_全零帧 = bytes(_帧字节)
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
                    # 一次读取一秒，按 20 毫秒切分，尾帧可以不足 20 毫秒。
                    while 数据 := 录音.readframes(_采样率):
                        if len(数据) % 2:
                            raise ValueError("WAV 文件不完整")
                        for i in range(0, len(数据), _帧字节):
                            yield 数据[i : i + _帧字节]
                    if 录音.tell() < 录音.getnframes():
                        raise ValueError("WAV 文件不完整")
                    return

    from ..ffmpeg.ffmpeg import _查找ffmpeg

    # 与 wave.readframes 一样按本机字节序输出，避免在大端系统上重复交换 WAV 采样。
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
        "s16le" if sys.byteorder == "little" else "s16be",
        "pipe:1",
    ]
    with subprocess.Popen(命令, stdout=subprocess.PIPE) as 解码:
        try:
            assert 解码.stdout is not None
            while 数据 := 解码.stdout.read(_帧字节):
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
            位置 += len(帧)
            缓冲.extend(帧)
            # 全零帧不用逐个检查。首尾任一采样超限即可确认有声，其他帧仍核对完整极值。
            if 数据 != _全零帧 and (
                abs(帧[0]) > 静音阈值
                or abs(帧[-1]) > 静音阈值
                or max(帧) > 静音阈值
                or min(帧) < -静音阈值
            ):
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
