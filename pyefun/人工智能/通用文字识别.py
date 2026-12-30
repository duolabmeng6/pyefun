"""RapidOCR 文字识别，需要 rapidocr-onnxruntime。"""

import os as _os
from collections import deque as _队列

# 单图的检测、方向和识别依次执行，避免每个会话都维持一组工作线程。
_引擎选项 = {"intra_op_num_threads": 1, "inter_op_num_threads": 1}

# 只保留一个空闲实例。取出后独占使用，其他并发调用无需等待。
_空闲 = _队列(maxlen=1)
if hasattr(_os, "register_at_fork"):
    # ONNX Runtime 不能在子进程析构父进程的线程池，必须在 fork 之前释放。
    _os.register_at_fork(before=_空闲.clear)


def 通用文字识别(图片路径: str) -> tuple:
    """返回 RapidOCR 的原始识别结果与用时。

    首次调用时加载模型。同一进程最多保留一个空闲引擎，每次都重新读取图片。

    Args:
        图片路径: RapidOCR 能读取的本地图片路径。
    """
    from rapidocr_onnxruntime import RapidOCR

    try:
        工厂, 引擎 = _空闲.pop()
    except IndexError:
        工厂, 引擎 = None, None
    if 引擎 is None or 工厂 is not RapidOCR:
        引擎 = RapidOCR(**_引擎选项)
    结果 = 引擎(图片路径)
    # 仅回收成功完成推理的实例，不复用异常中断后的内部状态。
    _空闲.append((RapidOCR, 引擎))
    return 结果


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
