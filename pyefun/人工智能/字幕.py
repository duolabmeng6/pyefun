"""把本地时间轴导出为 SRT 或 WebVTT 字幕，只用 Python 标准库。"""

import html
import os
from collections.abc import Iterable
from decimal import Decimal
from math import isfinite, ulp
from pathlib import Path
from typing import NamedTuple

from ..核心支持库._安全写入 import _安全新建, _文件路径


class 字幕片段(NamedTuple):
    """一段带起止时间的文字。时间都从媒体开头算起，单位为秒。

    用 `字幕片段(开始时间=0.5, 结束时间=2, 文本="你好")` 创建。
    可以按属性读取，也可以按 `开始, 结束, 文字 = 片段` 拆开使用。
    """

    开始时间: float
    结束时间: float
    文本: str


def _毫秒(秒: float) -> int:
    if type(秒) is int and 秒 >= 0:
        return 秒 * 1000
    if type(秒) is float and 秒 >= 0 and isfinite(放大 := 秒 * 1000):
        结果 = int(放大 + 0.5)
        # 给秒数的二进制表示和乘法各留一个浮点间距。可能跨过半毫秒时走精确计算。
        if abs(放大 - 结果) < 0.5 - 2 * ulp(放大):
            return 结果
    if isinstance(秒, bool) or not isinstance(秒, (int, float)):
        raise ValueError("字幕时间应为秒数")
    值 = Decimal(str(秒))
    if not 值.is_finite() or 值 < 0:
        raise ValueError("字幕时间须为非负有限数")
    # 用精确分数四舍五入，避免 Decimal 乘法受外部金额精度和舍入陷阱影响。
    分子, 分母 = 值.as_integer_ratio()
    return (分子 * 1000 + 分母 // 2) // 分母


def _时间码(毫秒: int, 分隔符: str) -> str:
    总秒, 余数 = divmod(毫秒, 1000)
    总分, 秒 = divmod(总秒, 60)
    时, 分 = divmod(总分, 60)
    return "%02d:%02d:%02d%s%03d" % (时, 分, 秒, 分隔符, 余数)


def 生成字幕(
    片段: Iterable[tuple[float, float, str]],
    保存地址: str | Path | None = None,
    *,
    格式: str | None = None,
) -> str:
    """把已有的起止秒数和文本转为字幕。可编辑各段文字后重新生成，无需识别模型。

    Args:
        片段: 按开始时间排列的 `字幕片段` 或三元组，每项依次为开始秒数、结束秒数、文本。
        保存地址: 可选的新文件路径，父目录须已存在。保存为 UTF-8 文本。
        格式: `srt` 或 `vtt`，省略时按文件扩展名选择。没有保存地址时默认 srt。

    Returns:
        完整字幕文本。时间四舍五入到毫秒。空序列生成空的 SRT 或仅含文件头的 WebVTT。

    Raises:
        ValueError: 格式无效、时间无序或为负、取整后结束不晚于开始，或文本为空。
        FileExistsError: 目标文件已存在。
        FileNotFoundError: 保存目录不存在。

    Examples:
        from pyefun.人工智能 import 生成字幕

        时间轴 = [(0.5, 2, "今天晴天"), (2.5, 4, "适合出门")]
        assert "00:00:00,500 --> 00:00:02,000" in 生成字幕(时间轴)
        assert 生成字幕(时间轴, 格式="vtt").startswith("WEBVTT")
    """
    目标 = None if 保存地址 is None else _文件路径(os.fspath(保存地址)).absolute()
    后缀 = 目标.suffix[1:].lower() if 目标 is not None else "srt"
    类型 = 后缀 if 格式 is None else 格式.lower()
    if 类型 not in {"srt", "vtt"} or (目标 is not None and 后缀 != 类型):
        raise ValueError("请使用 srt 或 vtt，并确保文件扩展名与格式相同")
    if 目标 is None:
        return _排版(片段, 类型)
    with _安全新建(目标) as 临时:
        结果 = _排版(片段, 类型)
        临时.write_text(结果, encoding="utf-8", newline="\n")
    return 结果


def _排版(片段: Iterable[tuple[float, float, str]], 类型: str) -> str:
    """逐段读取，允许直接消费离线识别产生的时间轴。"""
    分隔符 = "," if 类型 == "srt" else "."
    各段 = [] if 类型 == "srt" else ["WEBVTT\n\n"]
    上次开始 = 0
    for 编号, (开始, 结束, 文字) in enumerate(片段, 1):
        起, 止 = _毫秒(开始), _毫秒(结束)
        if 起 < 上次开始 or 止 <= 起:
            raise ValueError(f"第 {编号} 段起止时间无效或顺序错误")
        if not isinstance(文字, str) or not (内容 := 文字.strip()):
            raise ValueError(f"第 {编号} 段文本为空")
        行 = 内容.splitlines()
        if len(行) > 1:
            内容 = "\n".join(filter(None, map(str.strip, 行)))
        if 类型 == "srt":
            各段.append(f"{编号}\n")
        else:
            内容 = html.escape(内容, quote=False)
        各段.append(f"{_时间码(起, 分隔符)} --> {_时间码(止, 分隔符)}\n{内容}\n\n")
        上次开始 = 起
    return "".join(各段)
