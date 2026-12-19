"""腾讯翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import json


def 腾讯翻译(
    SecretId: str, SecretKey: str, 欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh"
) -> str | None:
    """使用腾讯接口翻译文本。源语言 auto 表示自动检测。遇到腾讯云 SDK 异常时返回 None。其他异常继续抛出。

    Args:
        SecretId: 开通机器翻译服务的腾讯云密钥 ID。
        SecretKey: 与密钥 ID 配对的密钥内容。
        欲翻译文本: 要发送给腾讯的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码，须由当前服务支持。
    """
    from tencentcloud.common import credential
    from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
    from tencentcloud.common.profile.client_profile import ClientProfile
    from tencentcloud.common.profile.http_profile import HttpProfile
    from tencentcloud.tmt.v20180321 import models, tmt_client

    try:
        cred = credential.Credential(SecretId, SecretKey)
        httpProfile = HttpProfile()
        httpProfile.endpoint = "tmt.tencentcloudapi.com"

        clientProfile = ClientProfile()
        clientProfile.httpProfile = httpProfile
        client = tmt_client.TmtClient(cred, "ap-guangzhou", clientProfile)

        req = models.TextTranslateRequest()
        params = {"SourceText": 欲翻译文本, "Source": 源语言, "Target": 目标语言, "ProjectId": 0}
        req.from_json_string(json.dumps(params))
        resp = client.TextTranslate(req)
        return json.loads(resp.to_json_string())["TargetText"]
    except TencentCloudSDKException:
        return None
