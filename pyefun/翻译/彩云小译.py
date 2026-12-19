"""彩云小译翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import json

import requests


def 彩云小译翻译(
    token: str, 欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh"
) -> str | None:
    """使用彩云小译接口翻译文本。源语言 auto 表示自动检测。请求或解析失败时返回 None。"""
    try:
        url = "https://api.interpreter.caiyunai.com/v1/translator"
        payload = {
            "source": [欲翻译文本],
            "trans_type": 源语言 + "2" + 目标语言,
            "request_id": "demo",
            "detect": True,
        }
        headers = {
            "content-type": "application/json",
            "x-authorization": "token " + token,
        }
        response = requests.request(
            "POST", url, data=json.dumps(payload), headers=headers, timeout=15
        )

        return json.loads(response.text)["target"][0]

    except Exception:
        return None
