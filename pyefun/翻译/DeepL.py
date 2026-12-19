"""DeepL翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import json
import random
import time

import requests


def getRandomNumber() -> int:
    """生成翻译请求标识，不修改全局随机种子。"""
    num = random.randint(0, 99999) + 8300000
    return num * 1000


def DeepL翻译(欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh") -> str:
    """使用 DeepL 接口翻译文本。源语言 auto 表示自动检测。未提取到译文时可能返回空文本。

    Args:
        欲翻译文本: 要发送给 DeepL 的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码。提交前会将两种语言代码转成大写。
    """
    headers = {
        "accept": "*/*",
        "content-type": "application/json",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 11_0_1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.88 Safari/537.36",
        "accept-language": "zh-Hans-CN;q=1, en-CN;q=0.9",
    }

    data = {
        "jsonrpc": "2.0",
        "method": "LMT_handle_texts",
        "params": {
            "splitting": "newlines",
            "lang": {"source_lang_user_selected": 源语言.upper(), "target_lang": 目标语言.upper()},
            "texts": [{"text": 欲翻译文本, "requestAlternatives": 3}],
            "timestamp": int(time.time() * 1000),
        },
        "id": getRandomNumber(),
    }
    response = requests.post(
        "https://www2.deepl.com/jsonrpc",
        headers=headers,
        data=json.dumps(data).encode("utf-8"),
        timeout=15,
    )
    响应 = response.json()
    结果 = 响应.get("result") if isinstance(响应, dict) else None
    候选 = 结果.get("texts") if isinstance(结果, dict) else None
    if not isinstance(候选, list) or not 候选 or not isinstance(候选[0], dict):
        return ""
    译文 = 候选[0].get("text")
    return 译文 if isinstance(译文, str) else ""
