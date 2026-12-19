"""离线验证对话状态、图片数据和钉钉入口，不读取开发者密钥。"""

import base64
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from pyefun.人工智能.ChatGPT import 机器人连续聊天
from pyefun.人工智能.图像生成 import 图像生成


def test_会话隔离与失败恢复(monkeypatch):
    bot = 机器人连续聊天("")
    bot.问答轮数 = 1
    bot.设定聊天内容("测试")
    monkeypatch.setattr(bot, "_获取机器人回答", lambda history: history[-1]["content"])
    assert bot.发送消息("第一轮") == "第一轮"
    assert bot.发送消息("第二轮") == "第二轮"
    assert [x["content"] for x in bot.问答列表] == ["测试", "第二轮", "第二轮"]
    monkeypatch.setattr(bot, "_获取机器人回答", MagicMock(side_effect=TimeoutError))
    with pytest.raises(TimeoutError):
        bot.发送消息("错误")
    assert len(bot.问答列表) == 3
    bot.清空对话()
    assert len(bot.问答列表) == 1


def test_图像响应(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    sdk = MagicMock()
    monkeypatch.setitem(sys.modules, "openai", sdk)
    client = sdk.OpenAI.return_value.__enter__.return_value
    client.images.generate.return_value.data = [
        SimpleNamespace(url=None, b64_json=base64.b64encode(b"image").decode())
    ]
    assert 图像生成("", "test").startswith("data:image/png;base64,")
    path = 图像生成("", "test", 是否保存图片=True)
    with open(path, "rb") as f:
        assert f.read() == b"image"


def test_服务示例(monkeypatch):
    pytest.importorskip("flask")
    from pyefun.人工智能 import aiserver

    monkeypatch.delenv("dingding_pp_secret", raising=False)
    client = aiserver.app.test_client()
    assert client.get("/").status_code == 200
    assert client.post("/aichat", json={}).status_code == 403
    assert client.get("/look?data=../example").status_code == 404


def test_markdown():
    pytest.importorskip("markdown")
    from pyefun.人工智能.markdown模块 import markdown转换为html

    assert "<h1>标题</h1>" in markdown转换为html("# 标题")


def 示例_多轮对话(api_key: str) -> list[str]:
    """手工运行会实际调用外部 API，可能产生费用。"""
    bot = 机器人连续聊天(api_key)
    return [bot.发送消息(q) for q in ("请给我5个随机数字", "找出最大的数字", "找出最小的数字")]


def test_单轮服务适配(monkeypatch):
    from pyefun.人工智能.ChatGPT import 聊天机器人

    sdk = MagicMock()
    monkeypatch.setitem(sys.modules, "openai", sdk)
    client = sdk.OpenAI.return_value.__enter__.return_value
    result = client.chat.completions.create.return_value
    result.choices = [SimpleNamespace(message=SimpleNamespace(content="  回答\n"))]
    assert 聊天机器人("", "问题") == "回答"
    assert client.chat.completions.create.call_args.kwargs["messages"][-1]["content"] == "问题"


def test_回调路由(monkeypatch):
    pytest.importorskip("flask")
    from pyefun.人工智能 import aiserver as app

    monkeypatch.setattr(app, "validate_sign", lambda *args: True)
    monkeypatch.setattr(app, "全局机器人", app.OrderedDict())
    monkeypatch.setattr(app, "_图片", app.OrderedDict())
    monkeypatch.setattr(app, "_回答", app.OrderedDict())
    monkeypatch.setenv("openai_api_key", "")
    monkeypatch.setenv("查看代码网址", "https://example.invalid")
    client = app.app.test_client()
    payload = {"text": {"content": "帮助"}, "senderId": "user"}
    assert client.post("/aichat", json={}).status_code == 400
    for content in ("帮助", "模式1", "模式2", "自定义,测试", "清空"):
        payload["text"]["content"] = content
        assert client.post("/aichat", json=payload).json["msgtype"] == "text"
    payload["text"]["content"] = "代码"
    assert client.post("/aichat", json=payload).status_code == 400
    bot = MagicMock()
    monkeypatch.setitem(sys.modules, "pyefun.模块.钉钉机器人", bot)
    monkeypatch.setattr(app.ChatGPT.机器人连续聊天, "发送消息", lambda *args: "<示例>")
    payload["sessionWebhook"] = "https://oapi.dingtalk.com/example"
    assert client.post("/aichat", json=payload).json["msgtype"] == "empty"
    bot.钉钉机器人.return_value.发送markdown消息.assert_called_once()
    response = client.get("/look?data=" + next(iter(app._回答)))
    assert response.mimetype == "text/plain" and response.get_data(as_text=True) == "<示例>"
    monkeypatch.setattr(app.图像生成, "图像生成", lambda *args: "data:image/png;base64,YWJj")
    assert client.post("/aichat_image", json=payload).json["msgtype"] == "markdown"
    response = client.get("/look?data=" + next(iter(app._图片)))
    assert response.mimetype == "image/png" and response.data == b"abc"
