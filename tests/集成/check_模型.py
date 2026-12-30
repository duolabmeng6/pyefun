"""显式运行安装包的离线模型测试。中文样本额外需要 fonts-noto-cjk。"""

import multiprocessing
import sys
from pathlib import Path

import numpy as np
import onnx
import pytest
from onnx import TensorProto, helper
from PIL import Image, ImageDraw, ImageFont

import pyefun
from pyefun.人工智能 import 通用文字识别
from pyefun.人工智能.ONNX分类模型推理 import 分类模型

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def 隔离运行目录(tmp_path, monkeypatch):
    """确认导入的是当前环境的 wheel，并隔离推理运行时写入的缓存。"""
    assert Path(pyefun.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))


@pytest.mark.parametrize("内容", [pytest.param("中文识别", id="noto"), "PYEFUN 2026", ""])
def test_RapidOCR自带模型识别单行和空白(内容):
    图片 = Image.new("RGB", (540, 150), "white")
    if 内容:
        字体 = (
            ImageFont.truetype("NotoSansCJK-Regular.ttc", size=64, index=2)
            if 内容 == "中文识别"
            else ImageFont.load_default(size=64)
        )
        ImageDraw.Draw(图片).text((270, 75), 内容, fill="black", font=字体, anchor="mm")
    图片.save("文字.png")

    assert 通用文字识别.通用文字识别获取文字("文字.png") == 内容
    结果 = 通用文字识别.通用文字识别获取Json("文字.png")
    if not 内容:
        assert 结果 == []
        return
    文字, 详情 = 结果
    assert 文字 == 详情["text"] == 内容
    assert len(详情["text_box_position"]) == 4
    assert 0 < float(详情["confidence"]) <= 1


def _识别票号():
    assert 通用文字识别.通用文字识别获取文字("票号.png") == "20261230"


@pytest.mark.skipif(sys.platform != "linux", reason="验证 Linux 旧程序显式使用的 fork 启动方式")
def test_父进程识别后子进程可以重新加载模型():
    图片 = Image.new("RGB", (600, 160), "white")
    ImageDraw.Draw(图片).text(
        (65, 24), "20261230", font=ImageFont.load_default(size=64), fill="black"
    )
    图片.save("票号.png")
    _识别票号()
    子进程 = multiprocessing.get_context("fork").Process(target=_识别票号)
    子进程.start()
    try:
        子进程.join(timeout=90)
        assert 子进程.exitcode == 0
    finally:
        if 子进程.is_alive():
            子进程.kill()
            子进程.join()
        子进程.close()


def test_ONNX通道均值模型预测三原色的类别和概率():
    """纯色图每个通道的均值可直接算出，能发现通道颠倒、归一化或标签映射错误。"""
    输入 = helper.make_tensor_value_info("rgb", TensorProto.FLOAT, [1, 3, 224, 224])
    输出 = helper.make_tensor_value_info("scores", TensorProto.FLOAT, [1, 3])
    均值 = helper.make_node("ReduceMean", ["rgb"], ["scores"], axes=[2, 3], keepdims=0)
    图 = helper.make_graph([均值], "rgb_mean", [输入], [输出])
    模型 = helper.make_model(图, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
    onnx.checker.check_model(模型)
    onnx.save(模型, "三原色.onnx")
    标签 = ["红", "绿", "蓝"]
    Path("标签.txt").write_text("\n".join(标签), encoding="utf-8")
    分类器 = 分类模型("三原色.onnx", "标签.txt")

    for 索引, 颜色 in enumerate(((255, 0, 0), (0, 255, 0), (0, 0, 255))):
        Image.new("RGB", (31, 21), 颜色).save("色块.png")
        assert 分类器.预测("色块.png") == (索引, 标签[索引])
        分数 = (np.array(颜色) / 255 - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
        权重 = np.exp(分数)
        # 推理以 float32 累加 224 × 224 个像素，和逐通道直接计算有舍入差。
        assert 分类器.result == pytest.approx(权重 / 权重.sum(), abs=1e-4)
        排序, 名称 = 分类器.取top5()
        assert 排序.tolist() == np.argsort(-分数).tolist()
        assert 名称 == [标签[i] for i in 排序]
