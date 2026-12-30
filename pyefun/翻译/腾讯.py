"""腾讯翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""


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
    from tencentcloud.common.common_client import CommonClient
    from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException

    try:
        # TMT 专用包 3.1.129 已移除文字翻译类。由通用 SDK 处理请求、签名和错误。
        cred = credential.Credential(SecretId, SecretKey)
        client = CommonClient("tmt", "2018-03-21", cred, "ap-guangzhou")
        params = {"SourceText": 欲翻译文本, "Source": 源语言, "Target": 目标语言, "ProjectId": 0}
        return client.call_json("TextTranslate", params)["Response"]["TargetText"]
    except TencentCloudSDKException:
        return None
