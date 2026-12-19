"""阿里云免费翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import requests


def 阿里云翻译2(欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh") -> str:
    """使用阿里云免费接口翻译文本。源语言 auto 表示自动检测。服务拒绝请求时返回其错误消息。

    Args:
        欲翻译文本: 要发送给阿里云网页翻译的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码，须由当前服务支持。
    """
    欲翻译文本 = requests.utils.quote(欲翻译文本)

    url = f"https://translate.alibaba.com/api/translate/text?domain=general&query={欲翻译文本}&srcLang={源语言}&tgtLang={目标语言}"
    headers = {
        "Host": "translate.alibaba.com",
        "accept": "*/*",
        "origin": "https://translate.alibaba.com",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36",
        "accept-language": "zh-Hans-CN;q=1, en-CN;q=0.9",
        "referer": "https://translate.alibaba.com/",
    }

    response = requests.get(url, headers=headers, timeout=15)
    data = response.json()
    if not data["success"]:
        return data["message"]

    return data["data"]["translateText"]
