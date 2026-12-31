"""验证图像像素和媒体时间。存取使用独立临时目录，窗口和截取命令使用替身。"""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call, patch

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun.ffmpeg import ffmpeg

通道 = st.integers(0, 255)
RGB = st.tuples(通道, 通道, 通道)


@st.composite
def 画布与坐标(draw):
    宽, 高 = draw(st.integers(1, 16)), draw(st.integers(1, 16))
    return 宽, 高, draw(st.integers(0, 宽 - 1)), draw(st.integers(0, 高 - 1))


@given(位置=画布与坐标(), 底色=RGB, 点色=RGB)
@example(位置=(3, 2, 2, 0), 底色=(0, 0, 0), 点色=(255, 0, 1))
@settings(deadline=None)
def test_OpenCV与Pillow绘制单点得到相同的整张RGB图(位置, 底色, 点色):
    """c328ff8 修正宽高顺序，156d349 修正默认画点只改变邻域的问题。"""
    pytest.importorskip("PIL")
    pytest.importorskip("cv2")
    from pyefun.图像处理 import 图像操作PIL类, 图像操作类

    宽, 高, x, y = 位置
    图 = 图像操作类().创建空白图片(宽, 高, 底色).绘制点(x, y, 点色)
    参照 = 图像操作PIL类().创建空白图片(宽, 高, 底色).绘制点(x, y, 点色)
    assert (图.宽度, 图.高度) == (宽, 高)
    assert tuple(图.取颜色(x, y)) == 点色[::-1]
    assert 图.到PIL().tobytes() == 参照.img.tobytes()


@given(短边=st.integers(1, 30), 差值=st.integers(1, 16), 横向=st.booleans(), 底色=RGB)
@example(短边=1, 差值=2, 横向=True, 底色=(255, 0, 1))
@settings(deadline=None)
def test_OpenCV新图按宽高创建并以中文路径后缀指定格式(短边, 差值, 横向, 底色):
    """c328ff8 修复新图尺寸和存储格式。由 Pillow 独立解码并识别文件格式。"""
    Image = pytest.importorskip("PIL.Image")
    pytest.importorskip("cv2")
    from pyefun.图像处理 import 图像操作类

    长边 = 短边 + 差值
    宽, 高 = (长边, 短边) if 横向 else (短边, 长边)
    图 = 图像操作类().创建空白图片(宽, 高, 底色)
    assert 图.img.shape[:2] == (高, 宽)
    with TemporaryDirectory() as 目录:
        for 后缀, 格式 in [(".png", "PNG"), (".jpg", "JPEG"), (".jpeg", "JPEG")]:
            路径 = Path(目录) / ("新建 图片" + 后缀)
            图.保存为文件(路径)
            with Image.open(路径) as 读回:
                assert 读回.format == 格式
                assert 读回.size == (宽, 高)
                assert 读回.getpixel((0, 0)) == pytest.approx(底色, abs=0 if 格式 == "PNG" else 3)
            assert 图像操作类(路径).img.shape[:2] == (高, 宽)


@given(边界=st.tuples(*[st.integers(-5, 15)] * 4))
@example(边界=(3, 1, 2, 2))
@example(边界=(0, 3, 6, 2))
@example(边界=(-2, -1, 13, 15))
@settings(deadline=None)
def test_剪裁限制在原图内且拒绝反向边界(边界):
    """730bed3 规定反向剪裁抛出 IndexError。相等边界仍可返回空图。"""
    pytest.importorskip("PIL")
    pytest.importorskip("cv2")
    import numpy as np

    from pyefun.图像处理 import 图像操作类

    像素 = np.arange(60, dtype=np.uint8).reshape(6, 10)
    图 = 图像操作类(像素)
    x1, y1, x2, y2 = 边界
    左, 上, 右, 下 = max(0, x1), max(0, y1), min(10, x2), min(6, y2)
    if 右 < 左 or 下 < 上:
        with pytest.raises(IndexError):
            图.剪裁(*边界)
    else:
        np.testing.assert_array_equal(图.剪裁(*边界).img, 像素[上:下, 左:右])


@given(灰度=st.binary(min_size=1, max_size=32), 键码=st.integers(-1, 255))
@example(灰度=bytes([12, 88, 255]), 键码=-1)
@settings(deadline=None)
def test_灰度图显示保持左右方向且OpenCV等待结束后关闭窗口(灰度, 键码):
    """完全替换窗口接口，验证 156d349 的灰度转换及 730bed3 的窗口清理。"""
    Image = pytest.importorskip("PIL.Image")
    cv2 = pytest.importorskip("cv2")
    import numpy as np

    from pyefun.图像处理 import 图像操作PIL类, 图像操作类

    图片 = Image.frombytes("L", (len(灰度), 1), 灰度)
    窗口 = Mock()
    窗口.waitKey.return_value = 键码
    with (
        patch.object(cv2, "imshow") as 显示,
        patch.object(cv2, "moveWindow"),
        patch.object(cv2, "waitKey", 窗口.waitKey),
        patch.object(cv2, "destroyWindow", 窗口.destroyWindow),
        patch.object(cv2, "destroyAllWindows", 窗口.destroyAllWindows),
    ):
        图像操作PIL类(图片).显示图片()
        assert 显示.call_args.args[1].tolist() == [[[值, 值, 值] for 值 in 灰度]]
        assert 窗口.method_calls == [call.waitKey(0), call.destroyWindow("show")]
        窗口.reset_mock()
        assert 图像操作类(np.asarray(图片)).显示图片() == 键码
        assert 窗口.method_calls == [call.waitKey(0), call.destroyWindow("show")]


@pytest.mark.parametrize("后端", ["Pillow", "OpenCV"])
@given(
    宽=st.integers(4, 16),
    高=st.integers(4, 16),
    底色=RGB,
    填色=RGB,
    比例=st.integers(0, 100),
    矩形=st.booleans(),
)
@example(宽=4, 高=5, 底色=(12, 0, 255), 填色=(5, 63, 1), 比例=0, 矩形=True)
@example(宽=6, 高=4, 底色=(2, 12, 0), 填色=(255, 0, 0), 比例=100, 矩形=False)
@settings(deadline=None)
def test_填充按通道混色且不改变边框(后端, 宽, 高, 底色, 填色, 比例, 矩形):
    """填充后仍支持翻转和读像素，覆盖旧版 Pillow 图像变成数组的情况。"""
    Image = pytest.importorskip("PIL.Image")
    if 后端 == "OpenCV":
        pytest.importorskip("cv2")
        from pyefun.图像处理 import 图像操作类 as 后端类
    else:
        from pyefun.图像处理 import 图像操作PIL类 as 后端类

    图 = 后端类().创建空白图片(宽, 高, 底色)
    if 矩形:
        图.绘制填充矩形(1, 1, 宽 - 2, 高 - 2, 填色, 比例 / 100)
    else:
        顶点 = [(1, 1), (宽 - 2, 1), (宽 - 2, 高 - 2), (1, 高 - 2)]
        图.绘制填充多边形(顶点, 填色, 比例 / 100)
    图 = 图.图像翻转左右().图像翻转左右()
    图片 = 图.到PIL() if 后端 == "OpenCV" else 图.img
    with TemporaryDirectory() as 目录:
        路径 = Path(目录) / "填色.png"
        图.保存为文件(路径)
        with Image.open(路径) as 读回:
            assert 读回.size == (宽, 高)
            assert 读回.tobytes() == 图片.tobytes()
    期望 = [(底 * (100 - 比例) + 色 * 比例) / 100 for 底, 色 in zip(底色, 填色, strict=True)]
    # Pillow 截断小数，OpenCV 舍入到最近整数。
    容差 = 0 if 比例 in (0, 100) else 1
    for x in range(宽):
        for y in range(高):
            像素 = 图片.getpixel((x, y))
            if x in (0, 宽 - 1) or y in (0, 高 - 1):
                assert 像素 == 底色
            else:
                assert 像素 == pytest.approx(期望, abs=容差)


def _时分秒(秒):
    return f"{秒 // 3600:02d}:{秒 // 60 % 60:02d}:{秒 % 60:02d}"


def _分秒(秒):
    return f"{秒 // 60:02d}:{秒 % 60:02d}"


@given(起点=st.integers(0, 172800), 时长=st.integers(0, 172800))
@example(起点=3599, 时长=2)
@example(起点=86399, 时长=3601)
def test_媒体时长不受起点和时间表示方式影响(起点, 时长):
    终点 = 起点 + 时长
    assert ffmpeg.minNums(_分秒(起点), _时分秒(终点)) == _分秒(时长)
    assert ffmpeg.minNums(_时分秒(起点), _分秒(终点)) == _分秒(时长)
    if 时长:
        with pytest.raises(ValueError):
            ffmpeg.minNums(_时分秒(终点), _分秒(起点))


@given(
    片名=st.text("中文剪辑 🌱(A)录音'0123", min_size=1, max_size=20),
    起点=st.integers(0, 86399),
    时长=st.integers(1, 7200),
)
@example(片名="夏天 的录音", 起点=59, 时长=120)
def test_快速截取按原值传递路径起点和时长(片名, 起点, 时长):
    """旧版传递了参数名字符串，带空格的路径也可能被拆开。"""
    源, 目标 = f"来源 {片名}.mp4", f"片段 {片名}.mp4"
    with (
        patch.object(ffmpeg.shutil, "which", return_value="ffmpeg"),
        patch.object(ffmpeg.subprocess, "run") as 运行,
    ):
        ffmpeg.视频_截取_快速(源, _时分秒(起点), _时分秒(时长), 目标)
    参数 = 运行.call_args.args[0]
    assert 参数[参数.index("-i") + 1] == 源
    assert 参数[参数.index("-ss") + 1] == _时分秒(起点)
    assert 参数[参数.index("-t") + 1] == _时分秒(时长)
    assert 参数[参数.index("-c") + 1] == "copy"
    assert 参数[-1] == 目标


@given(
    片段=st.lists(st.tuples(st.integers(1, 240), st.booleans()), min_size=2, max_size=6),
    双片=st.booleans(),
)
@example(片段=[(6, False), (12, True)], 双片=True)
@example(片段=[(12, True), (6, False), (18, True), (6, False)], 双片=False)
@example(片段=[(6, False), (6, False)], 双片=False)
def test_合成按顺序逐段匹配画面和音轨并补齐缺失的静音(片段, 双片):
    """c328ff8 使用替身探测与转码，核验合成图。真实短片见 tests/扩展/test_多媒体.py。"""
    if 双片:
        片段 = 片段[:2]
    with TemporaryDirectory() as 目录:
        # 数字文件名必须按数值排列。双片入口先播放第二个参数。
        输入 = [Path(目录) / f"{2 ** (i + 1)}.mp4" for i in range(len(片段))]
        目标 = str(Path(目录) / "成品.mp4")
        信息 = {}
        for 路径, (帧数, 有声) in zip(输入, 片段, strict=True):
            路径.touch()
            信息[路径] = (32, 24, 24, 帧数 / 24, 有声)
        with (
            patch.object(ffmpeg, "_探测", side_effect=信息.__getitem__),
            patch.object(ffmpeg, "_转码") as 转码,
        ):
            if 双片:
                ffmpeg.视频_合成单个(str(输入[1]), str(输入[0]), 目标)
            else:
                ffmpeg.视频_合成多个(目录, 目标)
    参数 = 转码.call_args.args
    assert [Path(参数[i + 1]) for i, 值 in enumerate(参数) if 值 == "-i"] == 输入
    滤镜 = 参数[参数.index("-filter_complex") + 1].split(";")
    需音轨 = any(有声 for _, 有声 in 片段)
    assert ("[audio]" in 参数) == 需音轨
    if not 需音轨:
        assert not any("anullsrc" in 行 or ":a:0]" in 行 for 行 in 滤镜)
    顺序 = ""
    for i, (帧数, 有声) in enumerate(片段):
        视频 = next(行 for 行 in 滤镜 if 行.endswith(f"[v{i}]"))
        assert 视频.startswith(f"[{i}:V:0]")
        顺序 += f"[v{i}]"
        if 需音轨:
            音频 = next(行 for 行 in 滤镜 if 行.endswith(f"[a{i}]"))
            assert 音频.startswith(f"[{i}:a:0]" if 有声 else "anullsrc")
            秒数 = float(音频.split("atrim=duration=")[1].split(",")[0])
            assert 秒数 * 24 == pytest.approx(帧数)
            顺序 += f"[a{i}]"
    assert 滤镜[-1].startswith(f"{顺序}concat=n={len(片段)}:v=1:a={int(需音轨)}")
