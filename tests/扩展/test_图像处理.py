"""使用内存样本验证图像处理，不访问桌面或外部文件。"""

import pytest


def test_PIL(tmp_path):
    pytest.importorskip("PIL")
    from pyefun.图像处理 import 图像操作PIL类
    from pyefun.图像处理.图像处理函数 import (
        image从字节集加载,
        image到字节集,
        图片_修改尺寸,
        图片_压缩,
    )

    image = 图像操作PIL类().创建空白图片(20, 40)
    assert image.取颜色(10, 10) == (255, 255, 255)
    image.绘制点(10, 10)
    assert image.取颜色(10, 10) == (255, 0, 0)
    image.绘制填充矩形(1, 1, 3, 3, 透明度=1)
    assert image.取颜色(2, 2) == (255, 0, 0)
    image.绘制矩形(3, 3, 5, 5).绘制圆形(12, 12, 3).绘制填充圆形(12, 12, 3)
    image.绘制多边形([(0, 0), (4, 4), (4, 0)]).绘制填充多边形([(0, 0), (4, 4), (4, 0)])
    assert (image.宽度, image.高度) == (20, 40)
    image.图像翻转左右().图像翻转上下().图像翻转180().图像翻转90()
    assert image.宽度 == 40
    image.图像翻转270().剪裁(2, 2, 10, 20).缩放(2)
    assert image.img.size == (16, 36)
    image.增强对比度().增强亮度().清晰度().高斯模糊().轮廓().边缘检测()
    assert image从字节集加载(image到字节集(image.img)).size == (16, 36)
    assert 图像操作PIL类().加载图片从base64(image.到base64()).宽度 == 16
    image.二值化().颜色翻转()
    assert image.img.mode == "L"
    path = tmp_path / "图.png"
    image.保存为文件(path)
    图片_修改尺寸(path, path, 4, 5)
    assert 图像操作PIL类(path).img.size == (4, 5)
    assert 图片_压缩(path) == path
    with pytest.raises(ValueError):
        图片_压缩(path, step=0)


@pytest.mark.parametrize("宽, 高", [(0, 8), (8, 0), (1, 1), (5, 1), (1, 5), (311, 207)])
def test_OpenCV底色各行独立且裁剪保留原图引用(宽, 高):
    pytest.importorskip("cv2")
    pytest.importorskip("PIL")
    from pyefun.图像处理 import 图像操作类

    图 = 图像操作类().创建空白图片(宽, 高, (5, 19, 210))
    assert 图.img.shape == (高, 宽, 3)
    assert 图.img.tobytes() == bytes([210, 19, 5]) * 宽 * 高
    if 宽 and 高:
        图.剪裁(-1, -1, 宽 + 1, 1).绘制点(0, 0, (255, 0, 0))
        assert tuple(图.取颜色(0, 0)) == (0, 0, 255)
        assert 图.img.tobytes()[3:] == bytes([210, 19, 5]) * (宽 * 高 - 1)


def test_OpenCV传入RGB图片时不复制相同模式():
    pytest.importorskip("cv2")
    pytest.importorskip("PIL")
    from unittest.mock import patch

    from PIL import Image

    from pyefun.图像处理 import 图像操作类

    图片 = Image.new("RGB", (16, 32), (10, 20, 30))
    with patch.object(图片, "convert", side_effect=AssertionError("无需转换")):
        图 = 图像操作类().加载图片从PIL(图片)
    图.绘制点(0, 0)
    assert 图片.getpixel((0, 0)) == (10, 20, 30)
    assert tuple(图.取颜色(1, 1)) == (30, 20, 10)
    图.加载图片从PIL(图片.convert("L"))
    assert 图.到PIL().tobytes() == 图片.convert("L").convert("RGB").tobytes()


def test_CV2(tmp_path):
    pytest.importorskip("cv2")
    pytest.importorskip("PIL")
    from pyefun.图像处理 import 图像操作类

    image = 图像操作类().创建空白图片(16, 32, (255, 0, 0))
    assert (image.宽度, image.高度) == (16, 32)
    assert tuple(image.取颜色(0, 0)) == (0, 0, 255)
    assert image.到PIL().getpixel((0, 0)) == (255, 0, 0)
    image.绘制点(1, 1).绘制矩形(3, 3, 4, 4).绘制填充矩形(6, 6, 8, 8)
    image.绘制多边形([(0, 0), (4, 4), (4, 0)]).绘制填充多边形([(0, 0), (4, 4), (4, 0)])
    image.图像翻转左右().图像翻转上下().缩放()
    assert 图像操作类().加载图片从字节集(image.到字节集()).宽度 == 16
    assert 图像操作类().加载图片从base64(image.到base64()).高度 == 32
    assert 图像操作类().加载图片从PIL(image.到PIL()).高度 == 32
    path = tmp_path / "图.png"
    image.保存为文件(path)
    assert 图像操作类(path).剪裁(0, 0, 3, 4).高度 == 4
    with pytest.raises(IndexError):
        image.剪裁(3, 3, 1, 1)
    assert image.二值化().颜色翻转().img.shape == (32, 16)
    assert image.二值化自动().img.shape == (32, 16)
