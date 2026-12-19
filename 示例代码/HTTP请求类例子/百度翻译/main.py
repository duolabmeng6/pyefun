"""通过百度官方翻译接口处理中文。直接运行使用模拟服务，不访问网站。"""

import os

from pyefun.翻译.百度 import 百度翻译 as 请求翻译


def 百度翻译(内容: str) -> str | None:
    """显式调用时向百度发送文本，密钥从环境读取。"""
    return 请求翻译(
        os.environ["BAIDU_APP_ID"],
        os.environ["BAIDU_SECRET_KEY"],
        内容,
        源语言="zh",
        目标语言="en",
    )


if __name__ == "__main__":
    from unittest.mock import patch

    with patch("pyefun.翻译.百度.requests.get") as 请求:
        请求.return_value.text = '{"trans_result":[{"dst":"Hello"}]}'
        print(请求翻译("demo", "demo", "你好", 源语言="zh", 目标语言="en"))
