"""腾讯翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import json


def 腾讯翻译(
    SecretId: str, SecretKey: str, 欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh"
) -> str | None:
    """使用腾讯接口翻译文本。源语言 auto 表示自动检测。请求或解析失败时返回 None。"""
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
