"""使用 RapidOCR 返回样本验证结果格式。"""

import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pyefun.人工智能 import 通用文字识别 as ocr


def test_解析(monkeypatch):
    boxes = [[[0.0, 1.5], [1, 2]], "中文", 0.98]
    monkeypatch.setattr(ocr, "通用文字识别", lambda _: ([boxes], 0.5))
    assert ocr.通用文字识别获取文字("test") == "中文"
    assert ocr.通用文字识别获取Json("test") == [
        "中文",
        {"text": "中文", "text_box_position": [(0, 1), (1, 2)], "confidence": "0.98"},
    ]
    monkeypatch.setattr(ocr, "通用文字识别", lambda _: (None, None))
    assert ocr.通用文字识别获取文字("test") == ""
    assert ocr.通用文字识别获取Json("test") == []


def 示例_识别图片(图片路径: str) -> tuple[str, list]:
    """准备本地样本及 OCR 依赖后手动识别。"""
    return ocr.通用文字识别获取文字(图片路径), ocr.通用文字识别获取Json(图片路径)


def test_连续识别复用引擎但每次读图(monkeypatch, tmp_path):
    路径 = tmp_path / "门店.png"

    def 识别(图片):
        assert 图片 == str(路径)
        return [([], 路径.read_bytes().hex(), 0.9)], 0.5

    工厂 = Mock(return_value=识别)
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", SimpleNamespace(RapidOCR=工厂))
    路径.write_bytes(b"1")
    assert ocr.通用文字识别获取文字(str(路径)) == "31"
    路径.write_bytes(b"2")
    assert ocr.通用文字识别获取Json(str(路径))[0] == "32"
    工厂.assert_called_once_with(intra_op_num_threads=1, inter_op_num_threads=1)

    新工厂 = Mock(return_value=识别)
    monkeypatch.setattr(sys.modules["rapidocr_onnxruntime"], "RapidOCR", 新工厂)
    ocr.通用文字识别(str(路径))
    新工厂.assert_called_once_with(intra_op_num_threads=1, inter_op_num_threads=1)


def test_识别失败的实例不再复用(monkeypatch):
    正常结果 = (None, None)
    工厂 = Mock(
        side_effect=[
            OSError("加载失败"),
            Mock(side_effect=ValueError("坏图")),
            Mock(return_value=正常结果),
        ]
    )
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", SimpleNamespace(RapidOCR=工厂))
    with pytest.raises(OSError, match="加载失败"):
        ocr.通用文字识别("图")
    with pytest.raises(ValueError, match="坏图"):
        ocr.通用文字识别("图")
    assert ocr.通用文字识别("图") is 正常结果
    assert ocr.通用文字识别("图") is 正常结果
    assert 工厂.call_count == 3


def test_并发任务不能同时占用相同引擎(monkeypatch):
    同步 = Barrier(2, timeout=10)

    class 引擎:
        def __init__(self, *, intra_op_num_threads, inter_op_num_threads):
            assert (intra_op_num_threads, inter_op_num_threads) == (1, 1)

        def __call__(self, 路径):
            if 路径:
                同步.wait()
            return self, 路径

    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", SimpleNamespace(RapidOCR=引擎))
    已有, _ = ocr.通用文字识别("")
    with ThreadPoolExecutor(2) as 池:
        (甲, 甲图), (乙, 乙图) = 池.map(ocr.通用文字识别, ["第一张", "第二张"])
    assert 甲 is not 乙 and 已有 in (甲, 乙)
    assert (甲图, 乙图) == ("第一张", "第二张")
    assert ocr.通用文字识别("")[0] in (甲, 乙)
