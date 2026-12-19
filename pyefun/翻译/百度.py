"""百度翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import hashlib
import json
import random

import requests


def 百度翻译(
    app_id: str, secret_key: str, 欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh"
) -> str | None:
    """使用百度接口翻译文本。源语言 auto 表示自动检测。请求或解析失败时返回 None。

    Args:
        app_id: 百度翻译开放平台的应用 ID。
        secret_key: 该应用对应的密钥。
        欲翻译文本: 要发送给百度的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码，须由当前服务支持。
    """

    q = 欲翻译文本
    from_lang = 源语言
    to_lang = 目标语言
    salt = random.randint(32768, 65536)
    sign = app_id + q + str(salt) + secret_key
    sign = hashlib.md5(sign.encode()).hexdigest()
    url = (
        "https://api.fanyi.baidu.com/api/trans/vip/translate?appid="
        + app_id
        + "&q="
        + requests.utils.quote(q)
        + "&from="
        + from_lang
        + "&to="
        + to_lang
        + "&salt="
        + str(salt)
        + "&sign="
        + sign
    )

    try:
        返回结果 = requests.get(url, timeout=15)
        json数据 = json.loads(返回结果.text)
        dst = str(json数据["trans_result"][0]["dst"])  # 获取翻译结果
        return dst
    except Exception:
        return None
