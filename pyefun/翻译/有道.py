"""有道翻译适配器。调用会将文本发送给第三方，服务可用性需单独验证。"""

import hashlib
import time
import uuid

import requests


def 有道翻译(
    app_id: str, SecretAccessKey: str, 欲翻译文本: str, 源语言: str = "auto", 目标语言: str = "zh"
) -> str | None:
    """使用有道接口翻译文本。源语言 auto 表示自动检测。请求或解析失败时返回 None。

    Args:
        app_id: 有道智云的应用 ID。
        SecretAccessKey: 该应用对应的密钥。
        欲翻译文本: 要发送给有道的原文。
        源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
        目标语言: 目标语言代码，须由当前服务支持。
    """
    try:
        YOUDAO_URL = "https://openapi.youdao.com/api"
        APP_KEY = app_id
        APP_SECRET = SecretAccessKey

        def encrypt(signStr):
            hash_algorithm = hashlib.sha256()
            hash_algorithm.update(signStr.encode("utf-8"))
            return hash_algorithm.hexdigest()

        def truncate(q):
            if q is None:
                return None
            size = len(q)
            return q if size <= 20 else q[0:10] + str(size) + q[size - 10 : size]

        def do_request(data):
            headers = {"Content-Type": "application/x-www-form-urlencoded"}
            return requests.post(YOUDAO_URL, data=data, headers=headers, timeout=15)

        q = 欲翻译文本
        data = {}
        data["from"] = 源语言
        data["to"] = 目标语言
        data["signType"] = "v3"
        curtime = str(int(time.time()))
        data["curtime"] = curtime
        salt = str(uuid.uuid1())
        signStr = APP_KEY + truncate(q) + salt + curtime + APP_SECRET
        sign = encrypt(signStr)
        data["appKey"] = APP_KEY
        data["q"] = q
        data["salt"] = salt
        data["sign"] = sign
        response = do_request(data)
        return response.json()["translation"][0]
    except Exception:
        return None
