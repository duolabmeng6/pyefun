"""检查 FFmpeg 命令及真实本地短片合成。"""

import errno
import shutil
import subprocess
from pathlib import Path
from threading import Event
from unittest.mock import Mock

import pytest

from pyefun.ffmpeg import ffmpeg as f


def test_时长():
    assert f.minNums("01:55", "03:02") == "01:07"
    assert f.minNums("00:00", "01:05:30") == "65:30"
    with pytest.raises(ValueError):
        f.minNums("00:05", "00:04")
    with pytest.raises(ValueError):
        f.minNums("00:00", "03:99")


def test_命令参数(monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(shutil, "which", lambda name: name)
    f.视频_截取_快速("输入 文件.mp4", "00:02", "00:05", "成品.mp4")
    run.assert_called_with(
        [
            "ffmpeg",
            "-nostdin",
            "-n",
            "-ss",
            "00:02",
            "-i",
            "输入 文件.mp4",
            "-t",
            "00:05",
            "-c",
            "copy",
            "成品.mp4",
        ],
        check=True,
    )
    f.视频_删除音频("输入.mp4", "成品.mp4")
    assert "-an" in run.call_args.args[0]
    f.视频_压缩("a.mp4", 64, 300, "b.mp4")
    assert run.call_args.args[0][-5:] == ["-b:a", "64k", "-b:v", "300k", "b.mp4"]
    f.视频_截取("a.mp4", "00:02", "00:07", "b.mp4")
    assert run.call_args.args[0][-2] == "00:05"
    f.视频_提取音频("a.mp4", "b.m4a")
    assert "-vn" in run.call_args.args[0]
    f.视频_合成("list.txt", "b.mp4")
    assert "concat" in run.call_args.args[0]
    f.音频_MP3转WAV("a.mp3", "b.wav")
    assert run.call_args.args[0][-1] == "b.wav"
    f.音频_截取("a.mp3", "00:01", "00:05", "b.mp3")
    assert run.call_args.args[0][-2] == "00:05"
    f.视频_音频_混合("a.mp3", "b.mp4", "c.mp4")
    assert "1:V:0" in run.call_args.args[0]


@pytest.mark.parametrize("情况", ["正常", "链接未生成", "中断"])
def test_中文清单按原顺序复制流且不改原件(tmp_path, monkeypatch, 情况):
    素材 = tmp_path / "培训课"
    素材.mkdir()
    (素材 / "上 半节.mp4").write_bytes(b"a")
    (素材 / "下半节.mp4").write_bytes(b"b")
    清单 = tmp_path / "播放顺序.txt"
    内容 = "# 回放\r\nfile '培训课/下半节.mp4'\r\nfile '培训课/上 半节.mp4'\r\nfile '培训课/下半节.mp4'"
    清单.write_bytes(内容.encode("utf-8-sig"))
    临时 = []

    def 转码(*参数):
        assert 参数[:3] == ("-f", "concat", "-i") and 参数[4:6] == ("-c", "copy")
        列表 = Path(参数[3])
        临时.append(列表)
        文件 = [
            列表.parent / 行.removeprefix("file ") for 行 in 列表.read_text("ascii").splitlines()
        ]
        assert 文件[0] == 文件[2]
        assert [片段.read_bytes() for 片段 in 文件] == [b"b", b"a", b"b"]
        if 情况 == "中断":
            raise subprocess.CalledProcessError(1, 参数)

    monkeypatch.setattr(f, "_转码", 转码)
    if 情况 == "中断":
        monkeypatch.setattr(Path, "symlink_to", Mock(side_effect=PermissionError))
        monkeypatch.setattr(Path, "hardlink_to", Mock(side_effect=OSError))
        with pytest.raises(subprocess.CalledProcessError):
            f.视频_合成(清单, tmp_path / "回放.mp4")
    else:
        if 情况 == "链接未生成":
            monkeypatch.setattr(Path, "symlink_to", Mock())
        f.视频_合成(清单, tmp_path / "回放.mp4")
    assert not 临时[0].parent.exists()
    assert 清单.read_bytes() == 内容.encode("utf-8-sig")
    assert sorted(p.read_bytes() for p in 素材.iterdir()) == [b"a", b"b"]


@pytest.mark.parametrize(
    "内容",
    [
        "file 'a.mp4'",
        "file '../开头.mp4'",
        "file '片段.mp4'\nduration 1",
        "file '片段.mp4",
        "file '缺失.mp4'",
    ],
)
def test_原生清单仍由转码程序处理(tmp_path, monkeypatch, 内容):
    (tmp_path / "开头.mp4").touch()
    目录 = tmp_path / "素材"
    目录.mkdir()
    for 名称 in ("a.mp4", "片段.mp4"):
        (目录 / 名称).touch()
    清单 = 目录 / "节目单.txt"
    清单.write_text(内容, encoding="utf-8")
    转码 = Mock()
    monkeypatch.setattr(f, "_转码", 转码)
    f.视频_合成(清单, "成片.mp4")
    转码.assert_called_once_with("-f", "concat", "-i", 清单, "-c", "copy", "成片.mp4")


def test_目标已有成片时不再准备临时片段(tmp_path, monkeypatch):
    清单 = tmp_path / "节目单.txt"
    清单.write_text("file '素材.mp4'", encoding="utf-8")
    (tmp_path / "素材.mp4").touch()
    目标 = tmp_path / "回放.mp4"
    目标.write_bytes(b"old")
    monkeypatch.setattr(f, "_查找ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(f, "TemporaryDirectory", Mock(side_effect=AssertionError))
    with pytest.raises(subprocess.CalledProcessError):
        f.视频_合成(清单, 目标)
    assert 目标.read_bytes() == b"old"


@pytest.mark.parametrize(
    ("操作", "参数", "文件名"),
    [
        (f.视频_提取音频, ("原片.mp4",), "原声.m4a"),
        (f.音频_MP3转WAV, ("原声.mp3",), "声音.WAV"),
        (f.音频_截取, ("原声.mp3", "00:01", "00:02"), "预告.mp3"),
    ],
)
@pytest.mark.parametrize("情况", ["中断", "同时保存", "成功"])
def test_旧音频接口只交付本次成功的文件(tmp_path, monkeypatch, 操作, 参数, 文件名, 情况):
    源 = tmp_path / 参数[0]
    源.write_bytes(b"input")
    目录 = tmp_path / "原声"
    目录.mkdir()
    目标 = 目录 / 文件名

    def 运行(命令, *, check):
        assert check and "-n" in 命令
        Path(命令[-1]).write_bytes(b"audio")
        if 情况 == "中断":
            raise subprocess.CalledProcessError(8, 命令)
        if 情况 == "同时保存":
            目标.write_bytes(b"other")

    monkeypatch.setattr(f, "_查找ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(subprocess, "run", 运行)
    if 情况 == "成功":
        assert 操作(源, *参数[1:], 目标) is None
        assert 目标.read_bytes() == b"audio"
    else:
        with pytest.raises(subprocess.CalledProcessError) as 错误:
            操作(源, *参数[1:], 目标)
        assert 错误.value.cmd[-1] == str(目标)
        if 情况 == "中断":
            assert 错误.value.returncode == 8
            assert not 目标.exists()
        else:
            assert 错误.value.returncode == errno.EEXIST
            assert 目标.read_bytes() == b"other"
    assert list(目录.iterdir()) == ([] if 情况 == "中断" else [目标])
    assert 源.read_bytes() == b"input"


def test_流式音频和无效目录保留原始参数(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("原声.wav").write_bytes(b"input")
    运行 = Mock()
    monkeypatch.setattr(f, "_查找ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(subprocess, "run", 运行)
    for 源, 输出 in [
        ("-", "预告.wav"),
        ("原声.wav", "pipe:1"),
        ("原声.wav", "file:预告.wav"),
        ("原声.wav", "切片.m3u8"),
        ("原声.wav", "缺少目录/预告.wav"),
    ]:
        f.音频_MP3转WAV(源, 输出)
        运行.assert_called_with(["ffmpeg", "-nostdin", "-n", "-i", 源, 输出], check=True)


def test_旧接口不依赖转码程序的重名返回码(tmp_path, monkeypatch):
    目标 = tmp_path / "交付 1.mp4"
    目标.write_bytes(b"old")
    运行 = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(f, "_查找ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(subprocess, "run", 运行)
    with pytest.raises(subprocess.CalledProcessError) as 错误:
        f.视频_删除音频("输入.mp4", 目标)
    assert 错误.value.returncode == errno.EEXIST
    assert 错误.value.cmd[-1] == str(目标)
    运行.assert_not_called()
    assert 目标.read_bytes() == b"old"


@pytest.mark.parametrize("冲突", ["已有列表", "分片", "新建列表", "中断", ""])
def test_点播列表包含全部片段且写入失败不覆盖旧文件(tmp_path, monkeypatch, 冲突):
    目标 = tmp_path / "#课程 回放.m3u8"
    分片 = [tmp_path / f"_课程 回放{i}.ts" for i in range(8)]
    旧文件 = 分片[4] if 冲突 == "分片" else 目标
    if 冲突 in ("已有列表", "分片"):
        旧文件.write_bytes(b"old")

    def 切片(*参数):
        assert 冲突 != "已有列表"
        列表 = Path(参数[-1])
        assert 列表.name == "_课程 回放.m3u8"
        for 片段 in 分片:
            (列表.parent / 片段.name).write_bytes(b"ts")
        if 冲突 == "中断":
            raise subprocess.CalledProcessError(1, 参数)
        if 冲突 == "新建列表":
            旧文件.write_bytes(b"old")
        assert 参数[参数.index("-f") + 1] == "hls"
        assert 参数[参数.index("-hls_list_size") + 1] == "0"
        列表.write_text("\n".join(p.name for p in 分片), encoding="utf-8")

    monkeypatch.setattr(f, "_转码", 切片)
    if not 冲突:
        assert f.视频_切片_ts("a.mp4", 目标) is None
        assert 目标.read_text(encoding="utf-8").splitlines() == [p.name for p in 分片]
        assert all(p.read_bytes() == b"ts" for p in 分片)
    elif 冲突 == "中断":
        with pytest.raises(subprocess.CalledProcessError):
            f.视频_切片_ts("a.mp4", 目标)
        assert not list(tmp_path.iterdir())
    else:
        with pytest.raises(FileExistsError):
            f.视频_切片_ts("a.mp4", 目标)
        assert list(tmp_path.iterdir()) == [旧文件]
        assert 旧文件.read_bytes() == b"old"


@pytest.mark.parametrize("损坏", [True, False])
def test_并发读取素材时按编号拼接或报告首个错误(tmp_path, monkeypatch, 损坏):
    后片已读 = Event()
    素材 = [tmp_path / f"{编号}.mp4" for 编号 in (1, 2, 3, 10)]
    for 片段 in reversed(素材):
        片段.touch()

    def 读取(路径):
        if 路径 == 素材[0]:
            assert 后片已读.wait(5)
        else:
            后片已读.set()
        if 损坏:
            raise ValueError(f"找不到视频流 {路径}")
        return int(路径.stem) * 32, 16, 24, 1, False

    转码 = Mock()
    monkeypatch.setattr(f, "_探测", 读取)
    monkeypatch.setattr(f, "_转码", 转码)
    目标 = tmp_path / "成片.mp4"
    if 损坏:
        with pytest.raises(ValueError) as 错误:
            f.视频_合成多个(tmp_path, 目标)
        assert str(错误.value) == f"找不到视频流 {素材[0]}"
        转码.assert_not_called()
    else:
        f.视频_合成多个(tmp_path, 目标)
        参数 = 转码.call_args.args
        assert list(参数[1:8:2]) == list(map(str, 素材))
        assert 参数[参数.index("-filter_complex") + 1].count("scale=32:16") == 4


@pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="需安装 ffmpeg 和 ffprobe"
)
def test_合成短片(tmp_path):
    folder = tmp_path / "输入 目录"
    folder.mkdir()
    a, b = folder / "10.mp4", folder / "2.mp4"
    for path, color, size, sound in [(a, "red", "64x32", True), (b, "blue", "32x32", False)]:
        source = ["-f", "lavfi", "-i", f"color=c={color}:s={size}:d=0.5:r=24"]
        if sound:
            source.extend(["-f", "lavfi", "-i", "sine=duration=0.5"])
        subprocess.run(["ffmpeg", "-v", "error", *source, str(path)], check=True)
    for filename, func, w in [
        ("双片.mp4", lambda dest: f.视频_合成单个(a, b, dest), 64),
        ("多片.mp4", lambda dest: f.视频_合成多个(folder, dest), 32),
    ]:
        dest = tmp_path / filename
        func(dest)
        width, height, rate, seconds, has_sound = f._探测(dest)
        assert (width, height, rate, has_sound) == (w, 32, 24, True)
        assert seconds == pytest.approx(1, abs=0.05)
        first = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(dest),
                "-frames:v",
                "1",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        assert first[2] > first[0]
