"""在进程内模拟服务协议，测试不会把文本发送给外部 API。"""

import importlib
import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests

from pyefun.翻译 import 朗读模块
from pyefun.翻译 import 翻译工厂类 as 工厂


@pytest.fixture(autouse=True)
def 禁止外网(monkeypatch):
    def 拦截(*args, **kwargs):
        pytest.fail("翻译测试禁止真实请求")

    monkeypatch.setattr(requests.Session, "request", 拦截)


@pytest.mark.parametrize(
    "模块,函数,凭据,方法,响应",
    [
        ("百度", "百度翻译", ("id", "key"), "get", {"trans_result": [{"dst": "你好"}]}),
        ("有道", "有道翻译", ("id", "key"), "post", {"translation": ["你好"]}),
        ("彩云小译", "彩云小译翻译", ("token",), "request", {"target": ["你好"]}),
        ("DeepL", "DeepL翻译", (), "post", {"result": {"texts": [{"text": "你好"}]}}),
        (
            "阿里云免费",
            "阿里云翻译2",
            (),
            "get",
            {"success": True, "data": {"translateText": "你好"}},
        ),
        ("搜狗免费", "搜狗翻译", (), "get", {"dit": "你好"}),
        ("爱词霸免费", "爱词霸翻译", (), "post", {"content": {"out": "你好"}}),
    ],
)
def test_请求与响应(monkeypatch, 模块, 函数, 凭据, 方法, 响应):
    应答 = Mock(text=json.dumps(响应, ensure_ascii=False, separators=(",", ":")))
    应答.json.return_value = 响应
    请求 = Mock(return_value=应答)
    monkeypatch.setattr(requests, 方法, 请求)
    适配器 = importlib.import_module("pyefun.翻译." + 模块)
    assert getattr(适配器, 函数)(*凭据, "hello") == "你好"
    assert 请求.call_count == 1
    assert 请求.call_args.kwargs["timeout"] > 0
    assert any(arg.startswith("https://") for arg in 请求.call_args.args)


def test_必应拒绝空授权(monkeypatch):
    授权 = Mock(text="")
    monkeypatch.setattr(requests, "get", Mock(return_value=授权))
    with pytest.raises(ValueError):
        工厂.必应翻译类().翻译("hello", "auto", "zh")
    授权.text = "test"
    返回 = Mock()
    返回.json.return_value = [{"translations": [{"text": "你好"}]}]
    monkeypatch.setattr(requests, "post", Mock(return_value=返回))
    assert 工厂.必应翻译类().翻译("hello", "auto", "zh") == "你好"


@pytest.mark.parametrize(
    "服务,对象,函数,凭据",
    [
        (工厂.百度, 工厂.百度翻译类, "百度翻译", ("id", "key")),
        (工厂.彩云小译, 工厂.彩云小译翻译类, "彩云小译翻译", ("key",)),
        (工厂.有道, 工厂.有道翻译类, "有道翻译", ("id", "key")),
        (工厂.腾讯, 工厂.腾讯翻译类, "腾讯翻译", ("id", "key")),
        (工厂.火山, 工厂.火山翻译类, "火山翻译", ("id", "key")),
        (工厂.阿里云, 工厂.阿里云翻译类, "阿里云翻译", ("id", "key")),
        (工厂.阿里云免费, 工厂.阿里云2翻译类, "阿里云翻译2", ()),
        (工厂.搜狗免费, 工厂.搜狗翻译类, "搜狗翻译", ()),
        (工厂.DeepL, 工厂.DeepL翻译类, "DeepL翻译", ()),
        (工厂.爱词霸免费, 工厂.爱词霸翻译类, "爱词霸翻译", ()),
    ],
)
def test_翻译器按名称注册与分发(monkeypatch, 服务, 对象, 函数, 凭据):
    回调 = Mock(return_value="你好")
    monkeypatch.setattr(服务, 函数, 回调)
    注册表 = 工厂.翻译工厂类()
    assert 注册表.取翻译模块("测试") is None
    注册表.注册翻译模块("测试", 对象(*凭据))
    assert 注册表.列出翻译模块() == ["测试"]
    assert 注册表.取翻译模块("测试").翻译("hello", "en", "zh") == "你好"
    回调.assert_called_once_with(*凭据, "hello", 源语言="en", 目标语言="zh")


def test_未实现的翻译不会伪造结果():
    with pytest.raises(NotImplementedError):
        工厂.谷歌翻译类().翻译("test", "auto", "zh")


def test_释放语音引擎(monkeypatch):
    引擎 = Mock()
    monkeypatch.setitem(sys.modules, "pyttsx3", SimpleNamespace(init=lambda: 引擎))
    朗读模块.speak("你好")
    引擎.say.assert_called_once_with("你好")
    引擎.stop.assert_called_once()
    朗读模块.stop_speaker()


def test_显式补丁(monkeypatch):
    原函数 = json.dumps
    from pyefun.补丁.ujson补丁 import 补丁json

    assert json.dumps is 原函数
    替身 = Mock()
    monkeypatch.setitem(sys.modules, "ujson", 替身)
    monkeypatch.setattr(json, "dumps", json.dumps)
    monkeypatch.setattr(json, "loads", json.loads)
    补丁json()
    assert json.dumps is 替身.dumps
    assert json.loads is 替身.loads
