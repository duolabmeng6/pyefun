"""搜狗免费翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import re

import requests


def 搜狗翻译(欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh") -> str:
    """使用搜狗免费接口翻译文本。源语言 auto 表示自动检测。未提取到译文时可能返回空文本。"""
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

    pattern = r'"dit":"([^"]*)"'
    match = re.search(pattern, data)
    text = match.group(1) if match else ""
    return text
