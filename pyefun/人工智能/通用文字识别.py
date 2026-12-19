"""RapidOCR 文字识别，需要 rapidocr-onnxruntime。"""


def 通用文字识别(图片路径: str) -> tuple:
    """返回 RapidOCR 的原始识别结果与用时。

    Args:
        图片路径: RapidOCR 能读取的本地图片路径。
    """
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()(图片路径)


def 通用文字识别获取文字(图片路径: str) -> str:
    """按识别顺序用空格连接文本，没有内容时返回空串。

    Args:
        图片路径: RapidOCR 能读取的本地图片路径。
    """
    result, _ = 通用文字识别(图片路径)
    return " ".join(text for _, text, _ in (result or []))


def 通用文字识别获取Json(图片路径: str) -> list[str | dict]:
    """返回交替排列的识别文本和详情字典。没有文字时返回空列表。

    列表每两项对应一段文本。字典中的 `text_box_position` 是整数坐标列表，
    `text` 是同一段文本，`confidence` 是用字符串表示的置信度。

    Args:
        图片路径: RapidOCR 能读取的本地图片路径。
    """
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
