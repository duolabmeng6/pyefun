"""阿里云翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import json


def 阿里云翻译(
    AccessKeyID: str,
    AccessKeySecret: str,
    欲翻译文本: str,
    源语言: str = "auto",
    目标语言: str = "zh",
) -> str | None:
    """使用阿里云接口翻译文本。源语言 auto 表示自动检测。请求或解析失败时返回 None。

    Args:
        AccessKeyID: 有机器翻译权限的阿里云访问密钥 ID。
        AccessKeySecret: 该访问密钥对应的密钥内容。
        欲翻译文本: 要发送给阿里云的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码，须由当前服务支持。
    """
    from aliyunsdkalimt.request.v20181012 import TranslateRequest
    from aliyunsdkcore.client import AcsClient

    client = AcsClient(
        AccessKeyID,  # 阿里云账号的AccessKey ID
        AccessKeySecret,  # 阿里云账号Access Key Secret
        "cn-hangzhou",  # 地域ID
    )
    try:
        request = TranslateRequest.TranslateRequest()
        request.set_SourceLanguage(源语言)  # 源语言
        request.set_Scene(
            "general"
        )  # 设置场景，商品标题：title，商品描述：description，商品沟通：communication
        request.set_SourceText(欲翻译文本)  # 原文
        request.set_FormatType("text")  # 翻译文本的格式
        request.set_TargetLanguage(目标语言)  # 目标语言
        request.set_method("POST")
        response = client.do_action_with_exception(request)
        json数据 = json.loads(response)
        return json数据["Data"]["Translated"]
    except Exception:
        return None
