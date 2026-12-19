"""使用 RapidOCR 返回样本验证结果格式。"""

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
