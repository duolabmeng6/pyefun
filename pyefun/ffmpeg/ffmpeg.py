"""通过 FFmpeg 处理本地媒体文件，失败时抛出子进程异常。

文件路径作为独立参数传入，无需手工加引号。转码时使用 -n 禁止覆盖目标文件。
系统无 ffmpeg 时尝试使用 `pyefun[video]` 提供的备用程序。按清单调用 `视频_合成` 只需 ffmpeg。
`媒体_取信息`、`媒体_取时长`、`获取_视频_信息`、`视频_合成单个` 和 `视频_合成多个` 会调用系统 ffprobe。
"""

import errno
import json
import math
import os
import re
import shlex
import shutil
import subprocess
from contextlib import ExitStack, suppress
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from ..核心支持库._安全写入 import _另存新文件, _安全新建, _文件路径

_首路音视频 = ("-map", "0:V:0", "-map", "0:a:0?")


def _查找ffmpeg() -> str:
    """供转码与语音识别共用，优先使用系统命令。"""
    executable = shutil.which("ffmpeg")
    if not executable:
        try:
            from imageio_ffmpeg import get_ffmpeg_exe
        except ModuleNotFoundError as 错误:
            错误.add_note("请安装系统 ffmpeg 并加入 PATH，或安装 pyefun[video]。")
            raise

        executable = get_ffmpeg_exe()
    return executable


_单文件音频 = frozenset(".aac .ac3 .aiff .flac .m4a .mka .mp3 .ogg .opus .wav .wma".split())


def _转码(*参数: str | Path, 暂存: bool = False) -> None:
    """在非交互模式下执行，避免等待用户确认覆盖。"""
    命令 = [_查找ffmpeg(), "-nostdin", "-n", *map(str, 参数)]
    目标 = 命令[-1]
    if 目标.startswith("-") and 目标 != "-":
        命令.insert(-1, "--")
    # 部分 FFmpeg 版本在 -n 拒绝写入时仍返回 0。旧接口约定抛出 CalledProcessError。
    if 目标 != "-" and os.path.lexists(目标):
        错误 = subprocess.CalledProcessError(errno.EEXIST, 命令)
        错误.add_note(f"目标已存在，未启动 FFmpeg：{目标}")
        raise 错误
    if 暂存:
        try:
            with _安全新建(_文件路径(目标).absolute()) as 临时:
                subprocess.run([*命令[:-1], str(临时)], check=True)
        except subprocess.CalledProcessError as 错误:
            错误.cmd = 命令
            raise
        except FileExistsError as 冲突:
            raise subprocess.CalledProcessError(errno.EEXIST, 命令) from 冲突
        return
    subprocess.run(命令, check=True)


def _处理音频(源: str | Path, 目标: str | Path, *选项: str) -> None:
    """本地文件写完再交付。流式输入、协议地址和播放列表仍由 FFmpeg 直接处理。"""
    目录, 文件名 = os.path.split(目标)
    暂存 = (
        os.path.splitext(文件名)[1].lower() in _单文件音频
        and ":" not in os.path.splitdrive(目标)[1]
        and os.fspath(源) != "-"
        and os.path.isfile(源)
        and os.path.isdir(目录 or ".")
    )
    _转码("-i", 源, *选项, 目标, 暂存=暂存)


def _导出(输入文件: str | Path, 保存地址: str | Path, *选项: str, 起点: str | None = None) -> Path:
    """把本地文件转为单个新文件。临时目录隔离半成品和 FFmpeg 的序列文件名。"""
    源 = _文件路径(os.fspath(输入文件)).absolute()
    目标 = _文件路径(os.fspath(保存地址)).absolute()
    if not 源.is_file():
        raise FileNotFoundError(f"找不到本地输入文件 {源}")
    if not 目标.suffix:
        raise ValueError("保存地址需要文件扩展名，例如 .mp4 或 .wav")
    with _安全新建(目标) as 临时:
        _转码(
            "-v",
            "error",
            "-abort_on",
            "empty_output",
            "-protocol_whitelist",
            "file",
            *(["-ss", 起点] if 起点 is not None else []),
            "-i",
            源,
            *选项,
            临时,
        )
        if not 临时.is_file() or not 临时.stat().st_size or list(临时.parent.iterdir()) != [临时]:
            raise ValueError("请使用能生成单个非空文件的输出格式")
    return 目标


def 视频_转换格式(输入文件: str | Path, 保存地址: str | Path) -> Path:
    """按扩展名转换视频格式，保留第一路画面和第一路音轨，无声视频也可用。

    例如将 MKV 转为 MP4。使用 FFmpeg 为目标容器选择的默认编码，忽略封面、字幕和其他音轨。

    Args:
        输入文件: 含视频画面的本地文件，例如 `"录像.mkv"`。
        保存地址: 新视频路径，例如 `"成片.mp4"`。父目录须已存在，输出格式需支持单文件。

    Returns:
        转码成功后的绝对路径。

    Raises:
        FileNotFoundError: 找不到输入文件或目标父目录。
        FileExistsError: 输出路径已存在，包括与输入文件同名的情况。
        ValueError: 保存地址缺少扩展名或未得到单个非空文件。
        CalledProcessError: 没有可用画面、文件损坏或 FFmpeg 不支持所选格式。
    """
    return _导出(输入文件, 保存地址, *_首路音视频)


def 视频_调整尺寸(
    输入文件: str | Path, 保存地址: str | Path, 宽度: int | None = None, 高度: int | None = None
) -> Path:
    """缩放视频，保留第一路音轨。只指定宽度或高度时按原画面像素比例计算另一边。

    自动计算的一边取接近的偶数。两边都指定时按给定尺寸输出，比例不同会拉伸画面。
    输出使用方形像素。常见 H.264 编码建议宽高都用偶数。

    Args:
        输入文件: 本地视频文件，无声视频也可以使用。
        保存地址: 新视频路径，例如 `"预览.mp4"`。父目录须已存在。
        宽度: 目标宽度，单位为像素。省略时按高度计算。
        高度: 目标高度，单位为像素。省略时按宽度计算。

    Returns:
        缩放后视频的绝对路径。

    Raises:
        ValueError: 未指定宽高、尺寸不是正整数或输出格式不符合单文件要求。
        FileNotFoundError: 找不到输入文件或目标父目录。
        FileExistsError: 输出路径已存在。
        CalledProcessError: 无法解码画面或编码器不支持指定尺寸或格式。
    """
    if 宽度 is None and 高度 is None:
        raise ValueError("宽度和高度至少指定一项")
    for 尺寸 in (宽度, 高度):
        if 尺寸 is not None and (type(尺寸) is not int or 尺寸 <= 0):
            raise ValueError("宽度和高度必须为正整数")
    滤镜 = f"scale={宽度 or -2}:{高度 or -2},setsar=1"
    return _导出(输入文件, 保存地址, *_首路音视频, "-vf", 滤镜)


def 音频_转换格式(输入文件: str | Path, 保存地址: str | Path) -> Path:
    """将音频或视频中的第一路音轨转成新格式，例如 MP4 转 MP3、FLAC 转 WAV。

    输出编码由扩展名决定。若只需原样复制音轨，可用 `视频_提取音频`。

    Args:
        输入文件: 含音轨的本地音频或视频文件。
        保存地址: 新音频路径，例如 `"配音.wav"`。父目录须已存在。

    Returns:
        转码成功后的绝对路径。

    Raises:
        FileNotFoundError: 找不到输入文件或目标父目录。
        FileExistsError: 输出路径已存在。
        ValueError: 保存地址缺少扩展名或未得到单个非空文件。
        CalledProcessError: 缺少音轨、输入损坏或 FFmpeg 不支持所选格式。
    """
    return _导出(输入文件, 保存地址, "-map", "0:a:0", "-vn")


def _时间偏移(时间: float | str) -> str:
    """将秒数和带小数的时分秒统一为 FFmpeg 可读取的非负秒数。"""
    if isinstance(时间, str) and ":" in 时间:
        整秒, 点, 小数 = 时间.partition(".")
        if 点 and not 小数.isdecimal():
            raise ValueError("秒的小数部分需要填写数字")
        时间 = str(_秒数(整秒)) + 点 + 小数
    if isinstance(时间, bool) or not isinstance(时间, (int, float, str)):
        raise ValueError("时间需要填写秒数或时间文本")
    秒 = float(时间)
    if not math.isfinite(秒) or 秒 < 0:
        raise ValueError("时间需要填写非负有限秒数")
    return f"{秒:.6f}"


def 视频_截图(输入文件: str | Path, 保存地址: str | Path, 时间: float | str = 0) -> Path:
    """从指定时间截取一帧，省略时间时保存第一帧。

    Args:
        输入文件: 本地视频文件，截取第一路画面，跳过附带的封面。
        保存地址: 新图片路径，支持 JPG、JPEG、PNG、BMP 和 WebP。父目录须已存在。
        时间: 从视频开头算起的秒数，也可传入 `分:秒` 或 `时:分:秒`，例如 `"01:02.5"`。

    Returns:
        图片的绝对路径。

    Raises:
        ValueError: 时间无效、图片扩展名不支持或未得到单个非空文件。
        FileNotFoundError: 找不到输入文件或目标父目录。
        FileExistsError: 输出路径已存在。
        CalledProcessError: 视频损坏、指定时刻后没有画面或 FFmpeg 缺少所需编码器。
    """
    if Path(保存地址).suffix.lower() not in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
        raise ValueError("请使用 JPG、JPEG、PNG、BMP 或 WebP 图片扩展名")
    return _导出(输入文件, 保存地址, "-map", "0:V:0", "-frames:v", "1", 起点=_时间偏移(时间))


def 获取_视频_信息(path: str | Path) -> None:
    """将 ffprobe 检测到的格式及流信息打印到控制台。

    Args:
        path: 本地视频文件路径。

    Raises:
        FileNotFoundError: 系统找不到 ffprobe，请确认可执行文件在 PATH 中。
        CalledProcessError: ffprobe 无法打开或解析输入文件。
    """
    data = subprocess.run(["ffprobe", "-i", path], capture_output=True, text=True, check=True)
    print(data.stdout + data.stderr)


def 视频_压缩(path: str, 音频比特率: int, 视频比特率: int, 保存地址: str) -> None:
    """指定音视频码率重新编码，单位为 kbit/s。

    Args:
        path: 本地视频文件路径。
        音频比特率: 音频目标码率，单位为 kbit/s，例如 128。
        视频比特率: 视频目标码率，单位为 kbit/s，例如 1500。
        保存地址: 新文件的保存路径，扩展名决定输出容器。请选择尚不存在的文件名。

    Raises:
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
    _转码("-i", path, "-b:a", f"{音频比特率}k", "-b:v", f"{视频比特率}k", 保存地址)


def 视频_切片_ts(path: str, 保存m3u8地址: str) -> None:
    """将视频编码为 H.264，复制音频并写入包含全部分片的 HLS 点播列表。

    Args:
        path: 本地视频文件路径，音频编码需与目标容器兼容。
        保存m3u8地址: 新列表路径，例如 output/index.m3u8。先创建目录，分片会保存在同一目录，依次命名为 index0.ts、index1.ts 等。

    Raises:
        FileExistsError: 播放列表或任一同名分片已存在。
        CalledProcessError: FFmpeg 无法转码或写入播放列表、切片。
    """
    目标 = _文件路径(os.fspath(保存m3u8地址)).absolute()
    if os.path.lexists(目标):
        raise FileExistsError(f"目标已存在 {目标}")
    # FFmpeg 的 -n 无法保护 HLS 分片。先独立生成，分片全部就绪后再放出列表。
    with TemporaryDirectory(dir=目标.parent) as 目录, ExitStack() as 回退:
        # 分片名直接写在列表中，避免被播放器解析为注释、查询参数或多行。
        列表 = Path(目录) / 目标.name.translate(str.maketrans("#?\r\n", "____"))
        _转码(
            "-i", path, "-c:v", "libx264", "-c:a", "copy", "-f", "hls", "-hls_list_size", "0", 列表
        )
        # 两次导出同名列表时都从同一片开始，避免各占一部分。
        for 分片 in sorted(列表.parent.iterdir()):
            if 分片 == 列表:
                continue
            新文件 = 目标.parent / 分片.name
            _另存新文件(分片, 新文件)
            回退.callback(新文件.unlink, missing_ok=True)
        _另存新文件(列表, 目标)
        回退.pop_all()


def 视频_截取(path: str, 截取时间: str, 结束时间: str, 保存地址: str) -> None:
    """按起止时间截取视频，自动计算片段时长。

    Args:
        path: 本地视频文件路径。
        截取时间: 起始时间，按 `分:秒` 或 `时:分:秒` 填写，各段用整数。
        结束时间: 结束时间点，按 `分:秒` 或 `时:分:秒` 填写，各段用整数。例如从 00:10 到 00:15 截取 5 秒。
        保存地址: 新文件的保存路径，扩展名决定输出容器。请选择尚不存在的文件名。

    Raises:
        ValueError: 时间格式无效、除最左一段外有数值超过 59，或结束时间早于开始时间。
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
    _转码("-i", path, "-ss", 截取时间, "-t", minNums(截取时间, 结束时间), 保存地址)


def 视频_截取_快速(path: str, 截取时间: str, 截取时长: str, 保存地址: str) -> None:
    """复制流以快速截取，起点可能对齐至相邻关键帧。

    Args:
        path: 本地视频文件路径。
        截取时间: 起点相对视频开头的偏移，例如 00:01:30 或 90。
        截取时长: 要保留的时长，例如 00:00:05 或 5 均表示 5 秒。
        保存地址: 新文件的保存路径，扩展名决定输出容器。请选择尚不存在的文件名。

    Raises:
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
    _转码("-ss", 截取时间, "-i", path, "-t", 截取时长, "-c", "copy", 保存地址)


def 视频_提取音频(path: str, 保存地址: str) -> None:
    """直接复制音轨，目标容器必须支持原编码。

    Args:
        path: 含音轨的本地视频文件路径。
        保存地址: 新音频文件路径。例如将 AAC 音轨写入 .m4a 文件。

    Raises:
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
    _处理音频(path, 保存地址, "-vn", "-codec", "copy")


def 视频_删除音频(path: str | None = None, 保存地址: str | None = None) -> None:
    """保留视频流并删除音轨。兼容历史空调用，省略两个路径时不执行操作。

    Args:
        path: 本地视频文件路径。处理视频时须同时指定保存地址。
        保存地址: 新文件的保存路径，扩展名决定输出容器。请选择尚不存在的文件名。

    Raises:
        ValueError: 仅提供一个路径或传入空字符串。
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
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
    """计算两个时间点之间经过的总分钟数和剩余秒数。

    Args:
        startTime: 开始时间，按 `分:秒` 或 `时:分:秒` 填写，各段用整数。
        endTime: 结束时间，按 `分:秒` 或 `时:分:秒` 填写，各段用整数。

    Returns:
        `分:秒` 字符串，两部分至少两位，例如一小时整返回 `60:00`。

    Raises:
        ValueError: 时间格式无效、除最左一段外有数值超过 59，或结束时间早于开始时间。

    Examples:
        from pyefun.ffmpeg.ffmpeg import minNums

        assert minNums("01:55", "03:02") == "01:07"
        assert minNums("00:00", "01:05:30") == "65:30"
    """
    duration = _秒数(endTime) - _秒数(startTime)
    if duration < 0:
        raise ValueError("结束时间早于开始时间")
    minutes, seconds = divmod(duration, 60)
    return f"{minutes:02d}:{seconds:02d}"


def 音频_MP3转WAV(path: str, 保存地址: str) -> None:
    """按输出文件扩展名转码，例如 MP3 转 WAV。

    Args:
        path: 待转码的本地音频路径。
        保存地址: 新音频文件路径。转为 WAV 时使用 .wav 扩展名。

    Raises:
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
    _处理音频(path, 保存地址)


def 音频_截取(path: str, 开始时间: str, 截取时长: str, 保存地址: str) -> None:
    """按起点和时长截取音频，可传入 FFmpeg 支持的时间格式。

    Args:
        path: 本地音频文件路径。
        开始时间: 起点相对音频开头的偏移，例如 00:01:30 或 90。
        截取时长: 要保留的时长，例如 00:00:05 或 5 均表示 5 秒。
        保存地址: 新文件的保存路径，扩展名决定输出容器。请选择尚不存在的文件名。

    Raises:
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
    _处理音频(path, 保存地址, "-ss", 开始时间, "-t", 截取时长)


def 视频_音频_混合(音频地址: str, 视频地址: str, 保存地址: str) -> None:
    """将第一路视频与外部第一路音轨合并。

    Args:
        音频地址: 提供第一路音轨的本地媒体文件路径。
        视频地址: 提供画面的本地视频路径。跳过内嵌封面，原视频中的音轨不会保留。
        保存地址: 新文件的保存路径，扩展名决定输出容器。请选择尚不存在的文件名。

    Raises:
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
    _转码("-i", 音频地址, "-i", 视频地址, "-map", "1:V:0", "-map", "0:a:0", 保存地址)


def _清单素材(清单: Path) -> list[Path]:
    """仅为本地简单清单生成别名，其他格式仍交给 FFmpeg 按原规则解析。"""
    素材 = []
    需要别名 = False
    try:
        if not 清单.is_file():
            return []
        with 清单.open(encoding="utf-8") as 文件:
            for 序号, 行 in enumerate(文件):
                if not 序号 and 行.startswith("\ufeff"):
                    需要别名 = True
                    行 = 行[1:]
                行 = 行.strip()
                if not 行 or 行.startswith("#") or 行 == "ffconcat version 1.0":
                    continue
                指令, 名称 = shlex.split(行)
                路径 = Path(名称)
                if (
                    指令 != "file"
                    or 路径.anchor
                    or ":" in 名称
                    or any(p.startswith(".") for p in 路径.parts)
                ):
                    return []
                if not re.fullmatch(r"[\w./-]+", 名称, re.ASCII):
                    需要别名 = True
                素材.append(路径)
        if 需要别名:
            根 = 清单.parent.resolve()
            来源 = [(根 / 路径).resolve(strict=True) for 路径 in 素材]
            if all(p.is_relative_to(根) and p.is_file() for p in 来源):
                return 来源
    except (OSError, ValueError, RuntimeError):
        pass
    return []


def 视频_合成(filelist: str, 保存文件名: str) -> None:
    """按 FFmpeg concat 清单中的顺序复制流，要求编码参数一致。

    Args:
        filelist: concat 格式的清单文件路径。每行按 `file 'clip.mp4'` 的形式引用相对清单所在目录的片段。只有 file 指令的 UTF-8 清单可使用中文和空格。
        保存文件名: 新文件的保存路径，扩展名决定输出容器。请选择尚不存在的文件名。

    Raises:
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg 执行失败。
    """
    with ExitStack() as 栈:
        素材 = [] if os.path.lexists(保存文件名) else _清单素材(Path(filelist))
        if 素材:
            # 只把数字别名写进临时清单，不关闭 concat 的安全检查。
            目录 = Path(
                栈.enter_context(TemporaryDirectory(dir=Path(保存文件名).absolute().parent))
            )
            别名 = {片段: str(i) for i, 片段 in enumerate(dict.fromkeys(素材))}
            for 片段, 编号 in 别名.items():
                文件 = 目录 / 编号
                with suppress(OSError):
                    文件.symlink_to(片段)
                if not 文件.is_file():
                    _另存新文件(片段, 文件)
            临时 = 目录 / "list.txt"
            临时.write_text("".join(f"file {别名[p]}\n" for p in 素材), encoding="ascii")
            filelist = str(临时)
        _转码("-f", "concat", "-i", filelist, "-c", "copy", 保存文件名)


def _探测数据(path: Path, *, 仅本地: bool = False) -> dict:
    """只查询基础字段，不读取媒体中的标签和封面内容。"""
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-of",
                "json",
                "-show_entries",
                "stream=codec_type,codec_name,width,height,avg_frame_rate,duration,sample_rate,channels"
                ":stream_disposition=attached_pic:format=duration",
                *(["-protocol_whitelist", "file"] if 仅本地 else []),
                "-i",
                str(path),
            ]
        )
    )


def _选取音视频(数据: dict) -> tuple[dict, dict]:
    """与转码时的 V:0、a:0 对应，跳过音频文件的内嵌封面。"""
    视频, 音频 = {}, {}
    for 项 in 数据.get("streams", ()):
        类型 = 项.get("codec_type")
        if not 视频 and 类型 == "video" and not 项.get("disposition", {}).get("attached_pic"):
            视频 = 项
        elif not 音频 and 类型 == "audio":
            音频 = 项
        if 视频 and 音频:
            break
    return 视频, 音频


def _有效秒数(值: object) -> float | None:
    try:
        秒 = float(str(值))
    except ValueError:
        return None
    return 秒 if math.isfinite(秒) and 秒 >= 0 else None


def 媒体_取信息(输入文件: str | Path) -> dict[str, str | int | float | bool | None]:
    """返回本地音视频的中文信息字典，供程序读取。需要系统 ffprobe。

    选择第一路非封面视频和第一路音频。时长优先取容器的秒数，缺失时取这两路流中较长的已知时长。
    画面宽高是编码像素尺寸，未应用播放时的旋转。

    Args:
        输入文件: 本地视频或音频文件路径。

    Returns:
        包含 `时长`、`有视频`、`有音频`、`宽度`、`高度`、`帧率`、`视频编码`、
        `音频编码`、`采样率` 和 `声道数`。帧率为平均每秒帧数，采样率单位为 Hz。未知数值和编码为 None。

    Raises:
        FileNotFoundError: 找不到本地文件或系统 ffprobe。
        CalledProcessError: ffprobe 无法读取或解析文件。
    """
    路径 = _文件路径(os.fspath(输入文件)).absolute()
    if not 路径.is_file():
        raise FileNotFoundError(f"找不到本地输入文件 {路径}")
    数据 = _探测数据(路径, 仅本地=True)
    视频, 音频 = _选取音视频(数据)
    时长 = _有效秒数(数据.get("format", {}).get("duration"))
    if 时长 is None:
        秒数 = (_有效秒数(项.get("duration")) for 项 in (视频, 音频))
        时长 = max((秒 for 秒 in 秒数 if 秒 is not None), default=None)
    try:
        帧率 = float(Fraction(视频.get("avg_frame_rate", "0/0")))
    except (ValueError, ZeroDivisionError):
        帧率 = 0
    采样率 = str(音频.get("sample_rate", ""))
    return {
        "时长": 时长,
        "有视频": bool(视频),
        "有音频": bool(音频),
        "宽度": 视频.get("width"),
        "高度": 视频.get("height"),
        "帧率": 帧率 if 帧率 > 0 else None,
        "视频编码": 视频.get("codec_name"),
        "音频编码": 音频.get("codec_name"),
        "采样率": int(采样率) if 采样率.isdecimal() else None,
        "声道数": 音频.get("channels"),
    }


def 媒体_取时长(输入文件: str | Path) -> float | None:
    """用系统 ffprobe 读取本地视频或音频的时长，单位为秒。

    Args:
        输入文件: 要检查的本地文件路径。

    Returns:
        文件时长。容器和音视频流都未报告有效时长时返回 None。

    Raises:
        FileNotFoundError: 找不到本地文件或系统 ffprobe。
        CalledProcessError: ffprobe 无法读取或解析文件。
    """
    秒 = 媒体_取信息(输入文件)["时长"]
    return float(秒) if 秒 is not None else None


def _探测(path: Path) -> tuple[int, int, float, float, bool]:
    """保留拼接使用的视频流时长优先规则和默认帧率。"""
    info = _探测数据(path)
    video, audio = _选取音视频(info)
    if not video:
        raise ValueError(f"找不到视频流 {path}")
    rate = video.get("avg_frame_rate", "0/0")
    fps = float(Fraction(rate)) if rate != "0/0" else 24.0
    duration = float(video.get("duration") or info["format"]["duration"])
    return video["width"], video["height"], fps, duration, bool(audio)


def _拼接(paths: list[Path], dest: str, *, 双片: bool = False) -> None:
    """统一视频规格，若至少一段有音轨则为无音轨的片段补齐静音。"""
    if len(paths) < 4:
        info = [_探测(path) for path in paths]
    else:
        from concurrent.futures import ThreadPoolExecutor

        # map 按输入顺序取回结果和异常，避免慢素材改变首片规格或报错顺序。
        with ThreadPoolExecutor(max_workers=4) as pool:
            info = list(pool.map(_探测, paths))
    width, height, rate, _, _ = info[-1] if 双片 else info[0]
    fps = rate if 双片 else 24
    audio = any(x[-1] for x in info)
    inputs = []
    filters = []
    streams = []
    for i, (path, (_, _, _, duration, has_audio)) in enumerate(zip(paths, info, strict=True)):
        inputs.extend(["-i", str(path)])
        filters.append(
            f"[{i}:V:0]setpts=PTS-STARTPTS,scale={width}:{height},setsar=1,fps={fps}[v{i}]"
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
    """递归合成 MP4。数字文件名按数值优先排序，统一为首片尺寸和每秒 24 帧。

    需要 ffprobe 读取各片段信息，达到 4 段时最多同时读取 4 段。
    只要有一段带音轨，其余无音轨片段会补上静音。

    Args:
        合成文件夹: 要递归扫描的目录。纯数字文件名优先，其余文件按完整路径排序。
        保存地址: 新文件的保存路径，扩展名决定输出容器。请使用新文件名，扫描时会排除该路径。

    Raises:
        ValueError: 目录中没有可合成的 MP4，或某个文件没有视频流。内嵌封面不算视频流。
        FileNotFoundError: 系统找不到 ffprobe，请确认可执行文件在 PATH 中。
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg、ffprobe 执行失败。
    """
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
    """按视频2、视频1的顺序拼接两段视频，输出尺寸以视频1为准。

    需要 ffprobe 读取两段视频信息。仅一段带音轨时，另一段会补上静音。

    Args:
        视频1: 排在后面的片段，决定成片的目标分辨率和帧率。
        视频2: 先播放的片段，将按视频1的画面规格缩放和调整帧率。
        保存地址: 新文件的保存路径，扩展名决定输出容器。请选择尚不存在的文件名。

    Raises:
        ValueError: 输入文件中找不到视频流。内嵌封面不算视频流。
        FileNotFoundError: 系统找不到 ffprobe，请确认可执行文件在 PATH 中。
        CalledProcessError: 目标已存在（未转码，返回码为 errno.EEXIST）或 FFmpeg、ffprobe 执行失败。
    """
    _拼接([Path(视频2), Path(视频1)], 保存地址, 双片=True)


def 运行2(cmd: str) -> str:
    """运行可信命令并返回标准输出，不解释 shell 重定向或管道。

    Args:
        cmd: 包含程序名和参数的可信命令，用引号包住带空格的参数。请勿拼接外部输入。

    Returns:
        命令的标准输出文本，保留末尾换行，不包含标准错误。

    Raises:
        ValueError: 命令中的引号没有闭合。
        FileNotFoundError: 找不到指定的可执行程序。
        CalledProcessError: 程序返回非零退出状态。
    """
    return subprocess.run(shlex.split(cmd), capture_output=True, text=True, check=True).stdout
