"""必应免费翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import requests


def 必应翻译(欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh-CHS") -> str:
    """使用必应免费接口翻译文本。源语言 auto 表示自动检测。服务变化可能导致网络或响应解析异常。

    Args:
        欲翻译文本: 要发送给必应的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码，例如简体中文用 `zh-CHS`。
    """
    auth = requests.get("https://edge.microsoft.com/translate/auth", timeout=10)
    auth.raise_for_status()
    token = auth.text.strip()
    if not token:
        raise ValueError("未取得翻译服务授权")
    reply = requests.post(
        "https://api.cognitive.microsofttranslator.com/translate",
        params={"from": "" if 源语言 == "auto" else 源语言, "to": 目标语言, "api-version": "3.0"},
        headers={"Authorization": "Bearer " + token},
        json=[{"Text": 欲翻译文本}],
        timeout=15,
    )
    reply.raise_for_status()
    return reply.json()[0]["translations"][0]["text"]
