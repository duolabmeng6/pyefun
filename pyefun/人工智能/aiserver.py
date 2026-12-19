"""钉钉机器人的 Flask 示例。配置从进程环境读取，导入时不加载文件或输出凭据。

仅用于可信网络中的开发实例。会话和回答链接保存在内存中，重启即失效。
运行文字机器人时还需安装 DingtalkChatbot。签名校验不代替部署层的访问控制。
"""

import base64
import hashlib
import hmac
import os
import secrets
import time
from collections import OrderedDict
from urllib.parse import urlsplit

from flask import Flask, Response, abort, jsonify, request

from . import ChatGPT, 图像生成

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
全局机器人: OrderedDict[str, ChatGPT.机器人连续聊天] = OrderedDict()
_回答: OrderedDict[str, str] = OrderedDict()
_图片: OrderedDict[str, bytes] = OrderedDict()


def validate_sign(sign: str | None, ts: str | None, app_secret: str | None, **kwargs) -> bool:
    """核验钉钉回调签名和毫秒级时间戳，允许十秒时钟偏差。

    Args:
        sign: 回调请求头 `Sign` 中的签名文本。
        ts: 请求头 `Timestamp` 中的 Unix 毫秒数，以字符串传入。
        app_secret: 与当前机器人对应的应用密钥，由服务端配置提供。
        kwargs: 为兼容旧调用保留的附加关键字参数，不参与校验。

    Returns:
        仅当请求时间在允许范围内且签名匹配时返回 `True`。缺少必要字段时返回 `False`。
    """
    if not sign or not ts or not app_secret or not sign.isascii():
        return False
    try:
        if abs(int(time.time() * 1000) - int(ts)) > 10000:
            return False
    except (TypeError, ValueError):
        return False
    digest = hmac.new(app_secret.encode(), f"{ts}\n{app_secret}".encode(), hashlib.sha256).digest()
    return hmac.compare_digest(sign, base64.b64encode(digest).decode("ascii"))


def _读取消息(密钥名称: str) -> tuple[dict, str]:
    """仅解析签名正确的文本消息。"""
    if not validate_sign(
        request.headers.get("Sign"), request.headers.get("Timestamp"), os.getenv(密钥名称)
    ):
        abort(403)
    data = request.get_json()
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("text"), dict)
        or not isinstance(data["text"].get("content"), str)
    ):
        abort(400)
    return data, data["text"]["content"].strip()


def _文本(内容: str) -> Response:
    """生成钉钉文本消息响应。"""
    return jsonify(msgtype="text", text={"content": 内容})


@app.get("/")
def hello_world() -> str:
    """返回服务存活标识。"""
    return "Hello dingding bot!"


@app.post("/aichat")
def aichat() -> Response:
    """按发送者维护会话，仅接受钉钉域名下的 HTTPS 会话回调。"""
    data, content = _读取消息("dingding_pp_secret")
    sender = data.get("senderId")
    if not isinstance(sender, str) or not sender:
        abort(400)
    if content == "帮助":
        return _文本("模式1 默认对话\n模式2 程序员\n自定义,系统提示\n清空 清空历史对话")
    if sender not in 全局机器人:
        全局机器人[sender] = ChatGPT.机器人连续聊天(os.environ["openai_api_key"])
        if len(全局机器人) > 128:
            全局机器人.popitem(last=False)
    bot = 全局机器人[sender]
    if content in ("清空", "模式1"):
        bot.清空对话()
        return _文本("清空成功" if content == "清空" else "已设定模式1-默认对话")
    if content == "模式2":
        bot.设定聊天内容("现在你是程序员,markdown格式回答。\n")
        return _文本("已设定模式2-程序员")
    if content.startswith("自定义,"):
        bot.设定聊天内容(content.removeprefix("自定义,"))
        return _文本("已设定自定义,内容为" + bot.聊天内容)
    webhook = data.get("sessionWebhook", "")
    if (
        not isinstance(webhook, str)
        or not webhook.startswith("https://oapi.dingtalk.com/")
        or urlsplit(webhook).hostname != "oapi.dingtalk.com"
    ):
        abort(400)
    from pyefun.模块.钉钉机器人 import 钉钉机器人

    answer = bot.发送消息(content)
    base = os.getenv("查看代码网址")
    if base and ("`" in answer or "代码" in content):
        token = secrets.token_urlsafe(32)
        _回答[token] = answer
        if len(_回答) > 128:
            _回答.popitem(last=False)
        answer = f"[查看原文本]({base.rstrip('/')}/look?data={token})\n\n{answer}"
    bot_sender = 钉钉机器人(webhook, os.getenv("钉钉webhook机器人秘钥", ""))
    bot_sender.发送markdown消息(answer)
    return jsonify(msgtype="empty")


@app.get("/look")
def look() -> Response:
    """凭随机链接读取暂存图片或回答。内容以 PNG 图片或纯文本返回，链接无效时返回 HTTP 404。"""
    token = request.args.get("data", "")
    if token in _图片:
        return Response(
            _图片[token],
            mimetype="image/png",
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )
    if token not in _回答:
        abort(404)
    return Response(
        _回答[token],
        mimetype="text/plain",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.post("/aichat_image")
def aichat_image() -> Response:
    """生成一张图片并通过钉钉 Markdown 回传 URL。"""
    _, content = _读取消息("dingding_pp_secret_image")
    url = 图像生成.图像生成(os.environ["openai_api_key"], content)
    if url.startswith("data:image/png;base64,"):
        base = os.getenv("查看代码网址")
        if not base:
            return _文本("当前模型返回内联图片，需设置查看代码网址以提供图片链接。")
        token = secrets.token_urlsafe(32)
        _图片[token] = base64.b64decode(url.partition(",")[2], validate=True)
        if len(_图片) > 8:
            _图片.popitem(last=False)
        url = f"{base.rstrip('/')}/look?data={token}"
    return jsonify(
        msgtype="markdown", markdown={"title": "已生成", "text": f"### {content}\n\n![图片]({url})"}
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=6688)
