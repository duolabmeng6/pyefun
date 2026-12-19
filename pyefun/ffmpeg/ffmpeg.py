"""通过 FFmpeg 处理本地媒体文件，失败时抛出子进程异常。

路径作为独立参数传入，无需手工加引号。命令行操作不会覆盖已有文件。
系统无 ffmpeg 时尝试使用 imageio-ffmpeg，合成和信息查询另需系统 ffprobe。
"""

import json
import shlex
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path


def _转码(*参数: str | Path) -> None:
    """在非交互模式下执行，避免等待用户确认覆盖。"""
    executable = shutil.which("ffmpeg")
    if not executable:
        from imageio_ffmpeg import get_ffmpeg_exe

        executable = get_ffmpeg_exe()
    subprocess.run([executable, "-nostdin", "-n", *map(str, 参数)], check=True)


def 获取_视频_信息(path: str | Path) -> None:
    """将 ffprobe 检测到的格式及流信息打印到控制台。"""
    data = subprocess.run(["ffprobe", "-i", path], capture_output=True, text=True, check=True)
    print(data.stdout + data.stderr)


def 视频_压缩(path: str, 音频比特率: int, 视频比特率: int, 保存地址: str) -> None:
    """指定音视频码率重新编码，单位为 kbit/s。"""
    _转码("-i", path, "-b:a", f"{音频比特率}k", "-b:v", f"{视频比特率}k", 保存地址)


def 视频_切片_ts(path: str, 保存m3u8地址: str) -> None:
    """将视频编码为 H.264，复制音频并写入 HLS 列表和切片。"""
    _转码("-i", path, "-c:v", "libx264", "-c:a", "copy", "-f", "hls", 保存m3u8地址)


def 视频_截取(path: str, 截取时间: str, 结束时间: str, 保存地址: str) -> None:
    """从开始时间截取到结束时间，接受 分:秒 或 时:分:秒。"""
    _转码("-i", path, "-ss", 截取时间, "-t", minNums(截取时间, 结束时间), 保存地址)


def 视频_截取_快速(path: str, 截取时间: str, 截取时长: str, 保存地址: str) -> None:
    """复制流以快速截取，起点可能对齐至相邻关键帧。"""
    _转码("-ss", 截取时间, "-i", path, "-t", 截取时长, "-c", "copy", 保存地址)


def 视频_提取音频(path: str, 保存地址: str) -> None:
    """直接复制音轨，目标容器必须支持原编码。"""
    _转码("-i", path, "-vn", "-codec", "copy", 保存地址)


def 视频_删除音频(path: str | None = None, 保存地址: str | None = None) -> None:
    """保留视频流并删除音轨。兼容历史空调用，省略两个路径时不执行操作。"""
    if path is None and 保存地址 is None:
        return
    if not path or not 保存地址:
        raise ValueError("需要同时传入源路径和保存地址")
    _转码("-i", path, "-c:v", "copy", "-an", 保存地址)


def _秒数(value: str) -> int:
    """将非负的分秒或时分秒串转为总秒数。"""
    fields = value.split(":")
    if len(fields) not in (2, 3) or not all(s.isdecimal() for s in fields):
        raise ValueError("时间应为 分:秒 或 时:分:秒")
    total = int(fields[0])
    for s in fields[1:]:
        if int(s) >= 60:
            raise ValueError("时间分量超出范围")
        total = total * 60 + int(s)
    return total


def minNums(startTime: str, endTime: str) -> str:
    """返回两个时间点之间的总分钟及秒数，如 65:30。结束早于开始时抛出 ValueError。"""
    duration = _秒数(endTime) - _秒数(startTime)
    if duration < 0:
        raise ValueError("结束时间早于开始时间")
    minutes, seconds = divmod(duration, 60)
    return f"{minutes:02d}:{seconds:02d}"


def 音频_MP3转WAV(path: str, 保存地址: str) -> None:
    """按输出文件扩展名转码，例如 MP3 转 WAV。"""
    _转码("-i", path, 保存地址)


def 音频_截取(path: str, 开始时间: str, 截取时长: str, 保存地址: str) -> None:
    """按起点和时长截取音频，可传入 FFmpeg 支持的时间格式。"""
    _转码("-i", path, "-ss", 开始时间, "-t", 截取时长, 保存地址)


def 视频_音频_混合(音频地址: str, 视频地址: str, 保存地址: str) -> None:
    """将第一路视频与外部第一路音轨合并。"""
    _转码("-i", 音频地址, "-i", 视频地址, "-map", "1:v:0", "-map", "0:a:0", 保存地址)


def 视频_合成(filelist: str, 保存文件名: str) -> None:
    """按 FFmpeg concat 清单中的顺序复制流，要求编码参数一致。"""
    _转码("-f", "concat", "-i", filelist, "-c", "copy", 保存文件名)


def _探测(path: Path) -> tuple[int, int, float, float, bool]:
    """返回宽、高、帧率、时长（秒）、是否有音轨。"""
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-of",
                "json",
                "-show_entries",
                "stream=codec_type,width,height,avg_frame_rate,duration:format=duration",
                str(path),
            ]
        )
    )
    video = next((x for x in info["streams"] if x["codec_type"] == "video"), None)
    if not video:
        raise ValueError(f"找不到视频流 {path}")
    rate = video.get("avg_frame_rate", "0/0")
    fps = float(Fraction(rate)) if rate != "0/0" else 24.0
    duration = float(video.get("duration") or info["format"]["duration"])
    return (
        video["width"],
        video["height"],
        fps,
        duration,
        any(x["codec_type"] == "audio" for x in info["streams"]),
    )


def _拼接(paths: list[Path], dest: str, *, 双片: bool = False) -> None:
    """统一视频规格，若至少一段有音轨则为无音轨的片段补齐静音。"""
    info = [_探测(path) for path in paths]
    width, height, rate, _, _ = info[-1] if 双片 else info[0]
    fps = rate if 双片 else 24
    audio = any(x[-1] for x in info)
    inputs = []
    filters = []
    streams = []
    for i, (path, (_, _, _, duration, has_audio)) in enumerate(zip(paths, info, strict=True)):
        inputs.extend(["-i", str(path)])
        filters.append(
            f"[{i}:v:0]setpts=PTS-STARTPTS,scale={width}:{height},setsar=1,fps={fps}[v{i}]"
        )
        streams.append(f"[v{i}]")
        if audio:
            source = f"[{i}:a:0]aresample=48000,apad" if has_audio else "anullsrc=r=48000:cl=stereo"
            filters.append(
                f"{source},atrim=duration={duration},asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo[a{i}]"
            )
            streams.append(f"[a{i}]")
    output = "[video][audio]" if audio else "[video]"
    filters.append("".join(streams) + f"concat=n={len(paths)}:v=1:a={int(audio)}{output}")
    mapping = ["-map", "[video]"]
    if audio:
        mapping.extend(["-map", "[audio]"])
    _转码(*inputs, "-filter_complex", ";".join(filters), *mapping, dest)


def 视频_合成多个(合成文件夹: str, 保存地址: str) -> None:
    """递归合成 MP4。数字文件名按数值优先排序，统一为首片尺寸和每秒 24 帧。"""
    paths = sorted(
        (
            p
            for p in Path(合成文件夹).rglob("*")
            if p.suffix.lower() == ".mp4"
            and p.is_file()
            and p.resolve() != Path(保存地址).resolve()
        ),
        key=lambda p: (0, int(p.stem), str(p)) if p.stem.isdecimal() else (1, 0, str(p)),
    )
    if not paths:
        raise ValueError("目录中没有 MP4 视频")
    _拼接(paths, 保存地址)


def 视频_合成单个(视频1: str, 视频2: str, 保存地址: str) -> None:
    """保持旧版顺序，先播放视频2再播放视频1，以视频1的尺寸输出。"""
    _拼接([Path(视频2), Path(视频1)], 保存地址, 双片=True)


def 运行2(cmd: str) -> str:
    """运行可信命令并返回标准输出，不解释 shell 重定向或管道。"""
    return subprocess.run(shlex.split(cmd), capture_output=True, text=True, check=True).stdout
