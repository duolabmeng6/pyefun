"""爱词霸免费翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import hashlib

import requests


def 爱词霸翻译(欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh") -> str:
    """使用爱词霸免费接口翻译文本。源语言 auto 表示自动检测。未提取到译文时可能返回空文本。

    Args:
        欲翻译文本: 要发送给爱词霸的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码，须由当前服务支持。
    """
    key = "6key_web_fanyiifanyiweb8hc9s98e" + 欲翻译文本.strip()
    sign = hashlib.md5(key.encode()).hexdigest()[:16]

    params = {"c": "trans", "m": "fy", "client": 6, "auth_user": "key_web_fanyi", "sign": sign}
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {"q": 欲翻译文本, "from": 源语言, "to": 目标语言}
    response = requests.post(
        "https://ifanyi.iciba.com/index.php", data=data, params=params, headers=headers, timeout=15
    )

    result = response.json()

    content = result.get("content", {})
    to_paragraphs = content.get("out", "")

    return to_paragraphs
