"""像素运算只用合成样本。桌面、字体、文字绘制和 OCR 均使用进程内替身。"""

import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from pyefun import 图像处理
from pyefun.人工智能 import 通用文字识别


@pytest.fixture
def PIL图片():
    pytest.importorskip("PIL")
    return 图像处理.图像操作PIL类().创建空白图片(6, 4, (10, 20, 30))


@pytest.fixture
def OpenCV():
    pytest.importorskip("PIL")
    pytest.importorskip("numpy")
    return pytest.importorskip("cv2")


@pytest.fixture
def 字体与画笔(monkeypatch):
    pytest.importorskip("PIL")
    from PIL import ImageDraw, ImageFont

    字体, 画笔 = Mock(), Mock()
    monkeypatch.setattr(ImageFont, "truetype", 字体)
    monkeypatch.setattr(ImageDraw, "Draw", 画笔)
    return 字体, 画笔


def test_未知图像后端():
    with pytest.raises(AttributeError, match="未知"):
        getattr(图像处理, "未知")


def test_PIL读取贴图与颜色统计(tmp_path, PIL图片):
    from PIL import Image

    路径 = tmp_path / "底色.png"
    PIL图片.保存为文件(路径)
    副本 = 图像处理.图像操作PIL类()
    副本.加载图片(路径)
    副本.绘制图片(Image.new("RGB", (2, 2), "red"), 1, 1, 3, 3)
    assert 副本.取颜色(1, 1) == (255, 0, 0)
    assert 副本.取颜色(3, 2) == (10, 20, 30)
    assert sorted(副本.取所有颜色()) == [(4, (255, 0, 0)), (20, (10, 20, 30))]
    assert 副本.重置图片大小(7, 5) is 副本
    assert (副本.宽度, 副本.高度) == (7, 5)


def test_PIL文字绘制(PIL图片, 字体与画笔):
    字体, 画笔 = 字体与画笔
    assert PIL图片.绘制文本("中文", 1, 2, color=(9, 8, 7), font_size=15) is PIL图片
    字体.assert_called_once_with("msyh.ttc", 15, encoding="utf-8")
    画笔.assert_called_once_with(PIL图片.img)
    画笔.return_value.text.assert_called_once_with((1, 2), "中文", (9, 8, 7), 字体.return_value)


@pytest.mark.parametrize(
    "方法, 参数, 图元, 顶点",
    [
        ("矩形", (41, 67, 5, 12), "polygon", [(41, 67), (5, 67), (5, 12), (41, 12)]),
        ("多边形", ([(2, 3), [7, 45], (36, 9)],), "polygon", [(2, 3), (7, 45), (36, 9)]),
        ("圆形", (990, 470, 15), "ellipse", (975, 455, 1005, 485)),
        ("圆形", (5, 7, 15), "ellipse", (-10, -8, 20, 22)),
        ("矩形", (1023, 511, 1023, 511), "polygon", [(1023, 511)] * 4),
    ],
)
def test_PIL小范围填充像素等同整图混合且不改原图(monkeypatch, 方法, 参数, 图元, 顶点):
    pytest.importorskip("PIL")
    from PIL import Image, ImageDraw

    原图 = Image.new("RGBA", (1024, 512), (20, 70, 80, 150))
    原图.info["单号"] = "青梅"
    原像素 = 原图.tobytes()
    颜色 = (77, 99, 30, 75)
    图层 = 原图.copy()
    getattr(ImageDraw.Draw(图层), 图元)(顶点, outline=颜色, fill=颜色)
    预期 = Image.blend(原图, 图层, 0.37)
    混合 = Mock(wraps=Image.blend)
    monkeypatch.setattr(Image, "blend", 混合)
    图 = 图像处理.图像操作PIL类(原图)
    assert getattr(图, "绘制填充" + 方法)(*参数, 颜色, 0.37) is 图
    assert 图.img.tobytes() == 预期.tobytes()
    assert 图.img.info == 原图.info and 图.img.info is not 原图.info
    assert 原图.tobytes() == 原像素
    assert all(调用.args[0].width < 原图.width for 调用 in 混合.call_args_list)


def test_PIL不透明填充仍保留原图和调色板模式的限制(PIL图片):
    from PIL import Image

    原图 = PIL图片.img
    PIL图片.绘制填充矩形(0, 0, 5, 3, 透明度=1)
    assert 原图.getpixel((0, 0)) == (10, 20, 30)
    assert PIL图片.取颜色(5, 3) == (255, 0, 0)
    调色板图 = Image.new("P", (256, 128))
    with pytest.raises(ValueError):
        图像处理.图像操作PIL类(调色板图).绘制填充圆形(8, 8, 3, 透明度=1)


def test_PIL系统查看器(PIL图片, monkeypatch):
    查看 = Mock()
    monkeypatch.setattr(PIL图片.img, "show", 查看)
    PIL图片.显示图片2()
    查看.assert_called_once_with()


def test_PIL转数组保持RGB(PIL图片):
    pytest.importorskip("numpy")
    数据 = PIL图片.到数据()
    assert 数据.shape == (4, 6, 3)
    assert tuple(数据[0, 0]) == (10, 20, 30)


@pytest.mark.parametrize("灰度", [False, True])
def test_PIL显示保持像素方向(PIL图片, OpenCV, monkeypatch, 灰度):
    PIL图片.绘制点(0, 0, (200, 40, 10))
    if 灰度:
        PIL图片.颜色翻转()
    显示, 等待, 关闭 = Mock(), Mock(), Mock()
    monkeypatch.setattr(OpenCV, "imshow", 显示)
    monkeypatch.setattr(OpenCV, "waitKey", 等待)
    monkeypatch.setattr(OpenCV, "destroyWindow", 关闭)
    assert PIL图片.显示图片() is PIL图片
    名称, 数据 = 显示.call_args.args
    assert 名称 == "show"
    assert tuple(数据[0, 0]) == PIL图片.img.convert("RGB").getpixel((0, 0))[::-1]
    等待.assert_called_once_with(0)
    关闭.assert_called_once_with("show")


def test_截图只保存模拟内容(monkeypatch, tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image, ImageGrab

    from pyefun.图像处理.图像处理函数 import 截图_取当前屏幕

    截图 = Mock(return_value=Image.new("RGB", (2, 3), (4, 5, 6)))
    monkeypatch.setattr(ImageGrab, "grab", 截图)
    文件 = tmp_path / "模拟截图.png"
    截图_取当前屏幕(文件)
    截图.assert_called_once_with()
    with Image.open(文件) as 图片:
        assert 图片.size == (2, 3)
        assert 图片.getpixel((0, 0)) == (4, 5, 6)


def test_压缩目标与参数校验(tmp_path, monkeypatch, PIL图片):
    from PIL import Image

    from pyefun.图像处理.图像处理函数 import 图片_压缩

    原图 = tmp_path / "原图.png"
    输出 = tmp_path / "新图.jpg"
    PIL图片.保存为文件(原图)
    with pytest.raises(ValueError, match="outfile"):
        图片_压缩(原图, mb=0)
    with pytest.raises(ValueError, match="quality"):
        图片_压缩(原图, 输出, quality=101)

    质量 = []

    def 模拟编码(self, path, *, quality):
        质量.append(quality)
        assert self.size == (6, 4)
        path.write_bytes(bytes(quality))

    monkeypatch.setattr(Image.Image, "save", 模拟编码)
    assert 图片_压缩(原图, 输出, mb=30 / 1024, step=10, quality=50) == (输出, 30 / 1024)
    assert 质量 == [50, 40, 30]
    质量.clear()
    assert 图片_压缩(原图, 输出, mb=0, step=10, quality=15) == (输出, 5 / 1024)
    assert 质量 == [15, 5]


def test_PNG忽略质量参数时不重复编码(tmp_path, monkeypatch, PIL图片):
    from PIL import Image

    from pyefun.图像处理.图像处理函数 import 图片_压缩

    原图 = tmp_path / "小票.png"
    输出 = tmp_path / "打印副本.PNG"
    PIL图片.保存为文件(原图)
    编码 = Image.Image.save
    次数 = []

    def 记录(self, 文件, *, quality):
        次数.append(quality)
        编码(self, 文件, quality=quality)

    monkeypatch.setattr(Image.Image, "save", 记录)
    assert 图片_压缩(原图, 输出, mb=0) == (输出, 输出.stat().st_size / 1024)
    assert 输出.read_bytes() == 原图.read_bytes()
    assert 次数 == [80]


def test_压缩另存的文件可正常解码(tmp_path, PIL图片):
    from PIL import Image

    from pyefun.图像处理.图像处理函数 import 图片_压缩

    原图 = tmp_path / "原图.png"
    输出 = tmp_path / "副本.jpg"
    PIL图片.保存为文件(原图)
    原始字节 = 原图.read_bytes()
    assert 图片_压缩(原图, 输出, mb=0, quality=0) == (输出, 输出.stat().st_size / 1024)
    assert 原图.read_bytes() == 原始字节
    with Image.open(输出) as 图片:
        assert 图片.format == "JPEG"
        assert 图片.size == (6, 4)


def test_OpenCV裁剪边界与编码失败(OpenCV, monkeypatch, tmp_path):
    图 = 图像处理.图像操作类().创建空白图片(12, 8)
    全图 = 图.剪裁(-2, -3, 15, 9)
    assert (全图.宽度, 全图.高度) == (12, 8)
    with pytest.raises(IndexError):
        图.剪裁(0, 5, 10, 2)
    with pytest.raises(ValueError, match="路径"):
        图.保存为文件()
    路径 = tmp_path / "未写入.png"
    monkeypatch.setattr(OpenCV, "imencode", Mock(return_value=(False, None)))
    with pytest.raises(OSError, match="无法编码"):
        图.保存为文件(路径)
    assert not 路径.exists()


def test_OpenCV显示和关闭窗口(OpenCV, monkeypatch):
    图 = 图像处理.图像操作类().创建空白图片(6, 4)
    桌面 = Mock()
    for 方法 in ("imshow", "moveWindow", "waitKey", "destroyWindow", "destroyAllWindows"):
        monkeypatch.setattr(OpenCV, 方法, getattr(桌面, 方法), raising=False)
    桌面.waitKey.return_value = 13
    assert 图.显示图片() == 13
    assert 桌面.method_calls == [
        call.imshow("show", 图.img),
        call.moveWindow("show", 0, 0),
        call.waitKey(0),
        call.destroyWindow("show"),
    ]

    桌面.waitKey.side_effect = KeyboardInterrupt
    桌面.destroyWindow.side_effect = OpenCV.error("预览已关闭")
    with pytest.raises(KeyboardInterrupt):
        图.显示图片()
    assert 桌面.destroyWindow.call_args_list == [call("show"), call("show")]
    桌面.destroyAllWindows.assert_not_called()


def test_OpenCV文字绘制与颜色通道(OpenCV, monkeypatch, 字体与画笔):
    图 = 图像处理.图像操作类().创建空白图片(8, 6, (10, 20, 30))
    写字 = Mock()
    monkeypatch.setattr(OpenCV, "putText", 写字)
    assert 图.绘制文本("demo", 1, 2, color=(2, 4, 6)) is 图
    写字.assert_called_once_with(
        图.img, "demo", (1, 2), OpenCV.FONT_HERSHEY_SIMPLEX, 0.5, (6, 4, 2), 1
    )
    字体, 画笔 = 字体与画笔
    assert 图.绘制文本汉字("中文", 2, 3, color=(2, 4, 6), font_size=12) is 图
    字体.assert_called_once_with("msyh.ttc", 12, encoding="utf-8")
    assert 画笔.call_args.args[0].getpixel((0, 0)) == (10, 20, 30)
    画笔.return_value.text.assert_called_once_with(
        (2, 3), "中文", (2, 4, 6), font=字体.return_value
    )
    assert tuple(图.取颜色(0, 0)) == (30, 20, 10)


def test_OpenCV绘制点命中指定坐标(OpenCV):
    图 = 图像处理.图像操作类().创建空白图片(8, 8)
    assert 图.绘制点(2, 3, color=(2, 4, 6)) is 图
    assert tuple(图.取颜色(2, 3)) == (6, 4, 2)
    assert tuple(图.取颜色(3, 3)) == (255, 255, 255)


@pytest.mark.parametrize(
    "函数,坐标",
    [("绘制填充矩形", (1, 1, 6, 6)), ("绘制填充多边形", ([(1, 1), (6, 1), (6, 6), (1, 6)],))],
)
@pytest.mark.parametrize("比例,颜色", [(0, (30, 20, 10)), (0.5, (35, 15, 105)), (1, (40, 10, 200))])
def test_OpenCV填充不影响区域外像素(OpenCV, 函数, 坐标, 比例, 颜色):
    图 = 图像处理.图像操作类().创建空白图片(8, 8, (10, 20, 30))
    assert getattr(图, 函数)(*坐标, color=(200, 10, 40), transparency=比例) is 图
    assert tuple(图.取颜色(0, 0)) == (30, 20, 10)
    assert tuple(图.取颜色(4, 4)) == 颜色


def test_文字识别转发路径并返回原始结果(monkeypatch):
    原始结果 = ([([[0, 0], [4, 5]], "样本", 0.95)], [0.1, 0.2])
    引擎 = Mock()
    引擎.return_value.return_value = 原始结果
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", SimpleNamespace(RapidOCR=引擎))
    assert 通用文字识别.通用文字识别("中文目录/样本.png") is 原始结果
    引擎.assert_called_once_with(intra_op_num_threads=1, inter_op_num_threads=1)
    引擎.return_value.assert_called_once_with("中文目录/样本.png")
