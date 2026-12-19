"""RapidOCR 文字识别，需要 rapidocr-onnxruntime。"""


def 通用文字识别(图片路径: str) -> tuple:
    """返回 RapidOCR 的原始识别结果与用时。"""
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()(图片路径)


def 通用文字识别获取文字(图片路径: str) -> str:
    """按识别顺序用空格连接文本，没有内容时返回空串。"""
    result, _ = 通用文字识别(图片路径)
    return " ".join(text for _, text, _ in (result or []))


def 通用文字识别获取Json(图片路径: str) -> list[str | dict]:
    """兼容旧格式，依次追加每段文本及包含坐标、文本和置信度的字典。"""
    result, _ = 通用文字识别(图片路径)
    results = []
    for box, text, score in result or []:
        results.append(text)
        results.append(
            {
                "text_box_position": [(int(x), int(y)) for x, y in box],
                "text": text,
                "confidence": str(score),
            }
        )
    return results
