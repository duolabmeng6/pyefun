"""火山翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import json


def 火山翻译(
    AccessKeyID: str,
    SecretAccessKey: str,
    欲翻译文本: str,
    源语言: str = "auto",
    目标语言: str = "zh",
) -> str | None:
    """使用火山接口翻译文本。源语言 auto 表示自动检测。请求或解析失败时返回 None。

    Args:
        AccessKeyID: 有机器翻译权限的火山引擎访问密钥 ID。
        SecretAccessKey: 与该 ID 对应的访问密钥。
        欲翻译文本: 要发送给火山的原文。
        源语言: 原文的语言代码。`auto` 会转换为空字符串，交给服务识别。
        目标语言: 目标语言代码，须由当前服务支持。
    """
    from volcengine.ApiInfo import ApiInfo
    from volcengine.base.Service import Service
    from volcengine.Credentials import Credentials
    from volcengine.ServiceInfo import ServiceInfo

    try:
        k_access_key = AccessKeyID  # https://console.volcengine.com/iam/keymanage/
        k_secret_key = SecretAccessKey
        k_service_info = ServiceInfo(
            "open.volcengineapi.com",
            {"Content-Type": "application/json"},
            Credentials(k_access_key, k_secret_key, "translate", "cn-north-1"),
            5,
            5,
        )
        k_query = {"Action": "TranslateText", "Version": "2020-06-01"}
        k_api_info = {"translate": ApiInfo("POST", "/", k_query, {}, {})}
        service = Service(k_service_info, k_api_info)
        if 源语言 == "auto":
            源语言 = ""
        body = {
            "SourceLanguage": 源语言,
            "TargetLanguage": 目标语言,
            "TextList": [欲翻译文本],
        }
        res = service.json("translate", {}, json.dumps(body))
        return json.loads(res)["TranslationList"][0]["Translation"]
    except Exception:
        return None
