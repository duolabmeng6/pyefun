"""在内存中绘字，检查两种后端的真实字形、颜色及缺少字体时的提示。"""

from pathlib import Path

import pytest

from pyefun import 图像处理


@pytest.fixture(params=["Pillow", "OpenCV"])
def 绘字(request):
    pytest.importorskip("PIL")
    if request.param == "OpenCV":
        pytest.importorskip("cv2")

    def 绘制(文字, 字号=24, **选项):
        # 原有的位置参数仍按文本、坐标、RGB、字号排列。
        if request.param == "OpenCV":
            图 = 图像处理.图像操作类().创建空白图片(120, 48)
            assert 图.绘制文本汉字(文字, 4, 3, (17, 82, 200), 字号, **选项) is 图
            return 图.到PIL()
        图 = 图像处理.图像操作PIL类().创建空白图片(120, 48)
        assert 图.绘制文本(文字, 4, 3, (17, 82, 200), 字号, **选项) is 图
        return 图.img

    return 绘制


@pytest.fixture
def 中文字体():
    ImageFont = pytest.importorskip("PIL.ImageFont")
    for 文件名 in ("msyh.ttc", "NotoSansCJK-Regular.ttc", "PingFang.ttc", "simhei.ttf"):
        try:
            return ImageFont.truetype(文件名, 24, encoding="utf-8")
        except OSError:
            continue
    pytest.skip("未安装可供真实绘字对照的中文字体")


def test_默认字体绘出可区分的汉字(绘字, 中文字体):
    你, 好 = 绘字("你"), 绘字("好")
    assert 你.tobytes() != 好.tobytes()
    for 图 in (你, 好):
        assert 图.getextrema()[0][0] < 255


def test_显式中文字体文件与直接绘制一致(绘字, 中文字体):
    from PIL import Image, ImageDraw

    参照 = Image.new("RGB", (120, 48), "white")
    ImageDraw.Draw(参照).text((4, 3), "你好", (17, 82, 200), font=中文字体)
    for 路径 in (中文字体.path, Path(中文字体.path)):
        assert 绘字("你好", font=路径).tobytes() == 参照.tobytes()


def test_显式字体对象保留已选字号(绘字):
    from PIL import Image, ImageDraw, ImageFont

    字体 = ImageFont.load_default(size=18)
    参照 = Image.new("RGB", (120, 48), "white")
    ImageDraw.Draw(参照).text((4, 3), "PyEfun", (17, 82, 200), font=字体)
    assert 绘字("PyEfun", 字号=9, font=字体).tobytes() == 参照.tobytes()


def test_显式路径无效时不改用系统同名字体(绘字, tmp_path):
    with pytest.raises(OSError, match="NotoSansCJK-Regular.ttc"):
        绘字("中文", font=tmp_path / "NotoSansCJK-Regular.ttc")


def test_无中文字体时提示安装或显式指定(绘字, monkeypatch):
    from PIL import ImageFont

    def 未安装(*args, **kwargs):
        raise OSError("cannot open resource")

    monkeypatch.setattr(ImageFont, "truetype", 未安装)
    with pytest.raises(OSError, match="安装.*font="):
        绘字("中文")
