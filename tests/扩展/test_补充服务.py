"""用 SDK 替身、内存消息和 Flask 测试客户端验证本地服务流程。"""

import base64
import hmac
import runpy
import sys
from collections import OrderedDict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import requests

from pyefun.人工智能 import ChatGPT, 图像生成


@pytest.fixture(autouse=True)
def 客户端(monkeypatch):
    """隔离 SDK 和 HTTP 出口，不读取真实服务配置。"""
    sdk = MagicMock()
    monkeypatch.setitem(sys.modules, "openai", sdk)
    monkeypatch.setattr(requests.Session, "request", Mock(side_effect=AssertionError("禁止联网")))
    monkeypatch.setenv("OPENAI_MODEL", "本地模型")
    monkeypatch.setenv("OPENAI_IMAGE_MODEL", "gpt-image-1")
    return sdk.OpenAI.return_value.__enter__.return_value


def _回答(内容):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=内容))])


def test_单轮和无历史模式(客户端):
    请求 = 客户端.chat.completions.create
    请求.side_effect = [_回答(" 答案\n"), _回答(None), _回答("第二次")]
    assert ChatGPT.聊天机器人("", "单轮") == "答案"
    assert 请求.call_args.kwargs["max_completion_tokens"] == 512

    聊天 = ChatGPT.机器人连续聊天("")
    聊天.问答轮数 = 0
    聊天.设定聊天内容("只看本轮")
    assert 聊天.发送消息("第一次") == ""
    assert 聊天.发送消息("第二次") == "第二次"
    系统 = {"role": "system", "content": "只看本轮"}
    assert 聊天.问答列表 == [系统]
    请求.assert_called_with(
        model="本地模型",
        max_completion_tokens=1024,
        messages=[系统, {"role": "user", "content": "第二次"}],
    )


@pytest.mark.parametrize(
    ("模型", "边长", "尺寸"),
    [("gpt-image-1", 512, "1024x1024"), ("自定义模型", 256, "256x256")],
)
def test_图片网址与保存(客户端, monkeypatch, tmp_path, 模型, 边长, 尺寸):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENAI_IMAGE_MODEL", 模型)
    网址 = "https://example.invalid/output.png"
    客户端.images.generate.return_value.data = [SimpleNamespace(url=网址, b64_json=None)]
    下载 = MagicMock()
    monkeypatch.setattr(requests, "get", 下载)
    响应 = 下载.return_value.__enter__.return_value
    响应.content = b"sample image"

    assert 图像生成.图像生成("", "图例", 边长) == 网址
    客户端.images.generate.assert_called_once_with(model=模型, prompt="图例", n=1, size=尺寸)
    下载.assert_not_called()
    文件 = Path(图像生成.图像生成("", "图例", 清晰度=边长, 是否保存图片=True))
    下载.assert_called_once_with(网址, timeout=30)
    响应.raise_for_status.assert_called_once_with()
    assert 文件.parent == tmp_path.resolve() and 文件.suffix == ".png"
    assert 文件.read_bytes() == 响应.content
    响应.raise_for_status.side_effect = requests.HTTPError("模拟下载失败")
    with pytest.raises(requests.HTTPError):
        图像生成.图像生成("", "图例", 是否保存图片=True)
    assert list(tmp_path.iterdir()) == [文件]


@pytest.mark.parametrize("响应", [[], [SimpleNamespace(url=None, b64_json=None)]])
def test_没有图片内容时不生成无效链接(客户端, 响应, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    客户端.images.generate.return_value.data = 响应
    with pytest.raises(ValueError, match="图片"):
        图像生成.图像生成("", "样例")
    assert not list(tmp_path.iterdir())


@pytest.fixture
def 本地服务(monkeypatch):
    pytest.importorskip("flask")
    from pyefun.人工智能 import aiserver as 服务

    monkeypatch.setitem(服务.app.config, "TESTING", True)
    for 名称 in ("全局机器人", "_回答", "_图片"):
        monkeypatch.setattr(服务, 名称, OrderedDict())
    monkeypatch.setattr(服务, "time", SimpleNamespace(time=lambda: 1680000000))
    for 名称 in ("dingding_pp_secret", "dingding_pp_secret_image", "openai_api_key"):
        monkeypatch.setenv(名称, "local-test")
    monkeypatch.setenv("钉钉webhook机器人秘钥", "")
    monkeypatch.setenv("查看代码网址", "https://example.invalid/")
    消息模块 = MagicMock()
    monkeypatch.setitem(sys.modules, "pyefun.模块.钉钉机器人", 消息模块)
    with 服务.app.test_client() as 客户:
        yield 服务, 客户, 消息模块.钉钉机器人.return_value


def _回调(客户, 内容, 路径="/aichat", 发送者="示例"):
    时间戳 = "1680000000000"
    签名值 = hmac.digest(b"local-test", f"{时间戳}\nlocal-test".encode(), "sha256")
    return 客户.post(
        路径,
        headers={"Timestamp": 时间戳, "Sign": base64.b64encode(签名值).decode("ascii")},
        json={
            "senderId": 发送者,
            "sessionWebhook": "https://oapi.dingtalk.com/example",
            "text": {"content": 内容},
        },
    )


def test_回调缺少发送者与过期时间格式(本地服务):
    服务, 客户, 消息 = 本地服务
    assert not 服务.validate_sign("test", "1680000000000", None)
    assert not 服务.validate_sign("test", "1680000010001", "local-test")
    assert not 服务.validate_sign("test", "未知", "local-test")
    assert _回调(客户, "帮助", 发送者=None).status_code == 400
    assert not 服务.全局机器人
    消息.发送markdown消息.assert_not_called()


def test_会话上限与回复链接(客户端, 本地服务):
    服务, 客户, 消息 = 本地服务
    服务.全局机器人.update((str(i), ChatGPT.机器人连续聊天("")) for i in range(128))
    服务._回答.update((str(i), "旧回答") for i in range(128))
    客户端.chat.completions.create.side_effect = [_回答("普通文字"), _回答("示例代码")]

    assert _回调(客户, " 提问 ").json == {"msgtype": "empty"}
    消息.发送markdown消息.assert_called_once_with("普通文字")
    assert len(服务.全局机器人) == 128 and "0" not in 服务.全局机器人
    assert 服务.全局机器人["示例"].问答列表[-2]["content"] == "提问"
    assert "0" in 服务._回答
    assert _回调(客户, "看看代码").json == {"msgtype": "empty"}
    assert len(服务._回答) == 128 and "0" not in 服务._回答
    标识 = next(reversed(服务._回答))
    消息.发送markdown消息.assert_called_with(
        f"[查看原文本](https://example.invalid/look?data={标识})\n\n示例代码"
    )
    assert 客户.get("/look", query_string={"data": 标识}).get_data(as_text=True) == "示例代码"


def test_网址图片与内联图片(客户端, 本地服务, monkeypatch):
    服务, 客户, 消息 = 本地服务
    链接 = "https://example.invalid/image.png"
    生成 = 客户端.images.generate
    生成.return_value.data = [SimpleNamespace(url=链接, b64_json=None)]
    结果 = _回调(客户, "云朵", "/aichat_image")
    assert 结果.json["markdown"]["text"] == f"### 云朵\n\n![图片]({链接})"
    assert not 服务._图片

    生成.return_value.data = [SimpleNamespace(url=None, b64_json="YWJj")]
    monkeypatch.delenv("查看代码网址")
    提示 = _回调(客户, "云朵", "/aichat_image")
    assert "查看代码网址" in 提示.json["text"]["content"]
    assert not 服务._图片

    monkeypatch.setenv("查看代码网址", "https://example.invalid")
    服务._图片.update((str(i), b"old") for i in range(8))
    响应 = _回调(客户, "云朵", "/aichat_image")
    assert len(服务._图片) == 8 and "0" not in 服务._图片
    标识 = next(reversed(服务._图片))
    assert f"https://example.invalid/look?data={标识}" in 响应.json["markdown"]["text"]
    assert 客户.get("/look", query_string={"data": 标识}).data == b"abc"
    消息.发送markdown消息.assert_not_called()


def test_脚本入口使用本机地址(monkeypatch):
    flask = pytest.importorskip("flask")
    启动 = Mock()
    monkeypatch.setattr(flask.Flask, "run", 启动)
    monkeypatch.delitem(sys.modules, "pyefun.人工智能.aiserver", raising=False)
    runpy.run_module("pyefun.人工智能.aiserver", run_name="__main__")
    启动.assert_called_once_with(host="127.0.0.1", port=6688)
