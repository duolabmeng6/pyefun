"""搜狗免费翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import json
import re

import requests


def 搜狗翻译(欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh") -> str:
    """使用搜狗免费接口翻译文本。源语言 auto 表示自动检测。未提取到译文时可能返回空文本。

    Args:
        欲翻译文本: 要发送给搜狗的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码，须由当前服务支持。
    """
    url = "https://fanyi.sogou.com/text"
    headers = {"User-Agent": "Mozilla/5.0"}
    params = {
        "keyword": 欲翻译文本,
        "transfrom": 源语言,
        "transto": 目标语言,
        "model": "general",
    }
    response = requests.get(url, headers=headers, params=params, timeout=15)
    data = response.text

    # 网页在脚本中嵌入 JSON，只解析首个 dit 字符串，保留引号、换行和 Unicode。
    字段 = re.search(r'"dit"\s*:\s*(?=")', data)
    if 字段 is None:
        return ""
    try:
        译文, _ = json.JSONDecoder().raw_decode(data, 字段.end())
    except json.JSONDecodeError:
        return ""
    return 译文
