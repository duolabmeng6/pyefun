"""通过进程内替身检查服务 SDK、HTTP、语音和可选调试依赖。"""

import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call
from urllib.parse import parse_qs, urlsplit

import pytest
import requests

from pyefun import 调试
from pyefun.翻译 import (
    DeepL,
    彩云小译,
    必应免费,
    搜狗免费,
    有道,
    朗读模块,
    火山,
    爱词霸免费,
    百度,
    腾讯,
    阿里云,
    阿里云免费,
)


@pytest.fixture(autouse=True)
def 隔离外部调用(monkeypatch):
    def 拒绝(*args, **kwargs):
        pytest.fail("测试不允许真实网络、朗读或进程调用")

    monkeypatch.setattr(requests.Session, "request", 拒绝)
    monkeypatch.setattr(有道, "uuid", SimpleNamespace(uuid1=lambda: "offline"))
    monkeypatch.setattr(朗读模块, "multiprocessing", SimpleNamespace(Process=拒绝))
    monkeypatch.setattr(朗读模块, "_监控", None)
    monkeypatch.setattr(朗读模块, "_停止", Mock())
    monkeypatch.setitem(sys.modules, "pyttsx3", SimpleNamespace(init=拒绝))


def test_阿里云请求参数与错误返回(monkeypatch):
    客户端 = Mock()
    请求 = Mock()
    monkeypatch.setitem(sys.modules, "aliyunsdkcore.client", SimpleNamespace(AcsClient=客户端))
    monkeypatch.setitem(
        sys.modules,
        "aliyunsdkalimt.request.v20181012",
        SimpleNamespace(TranslateRequest=SimpleNamespace(TranslateRequest=请求)),
    )
    发送 = 客户端.return_value.do_action_with_exception
    发送.return_value = '{"Data":{"Translated":"你好"}}'.encode()
    assert 阿里云.阿里云翻译("id", "key", "hello", "en", "zh") == "你好"
    客户端.assert_called_once_with("id", "key", "cn-hangzhou")
    请求.return_value.set_SourceLanguage.assert_called_once_with("en")
    请求.return_value.set_TargetLanguage.assert_called_once_with("zh")
    请求.return_value.set_SourceText.assert_called_once_with("hello")
    请求.return_value.set_Scene.assert_called_once_with("general")
    请求.return_value.set_FormatType.assert_called_once_with("text")
    请求.return_value.set_method.assert_called_once_with("POST")
    发送.assert_called_once_with(请求.return_value)
    发送.return_value = b'{"Data":{}}'
    assert 阿里云.阿里云翻译("id", "key", "hello") is None


@pytest.mark.parametrize("源语言,预期", [("auto", ""), ("en", "en")])
def test_火山翻译语言映射与异常(monkeypatch, 源语言, 预期):
    认证, 服务配置, 接口, 服务 = Mock(), Mock(), Mock(), Mock()
    for 路径, 名称, 替身 in [
        ("volcengine.Credentials", "Credentials", 认证),
        ("volcengine.ServiceInfo", "ServiceInfo", 服务配置),
        ("volcengine.ApiInfo", "ApiInfo", 接口),
        ("volcengine.base.Service", "Service", 服务),
    ]:
        monkeypatch.setitem(sys.modules, 路径, SimpleNamespace(**{名称: 替身}))

    发送 = 服务.return_value.json
    发送.return_value = '{"TranslationList":[{"Translation":"你好"}]}'
    assert 火山.火山翻译("id", "key", "hello", 源语言, "zh") == "你好"
    认证.assert_called_once_with("id", "key", "translate", "cn-north-1")
    服务配置.assert_called_once_with(
        "open.volcengineapi.com", {"Content-Type": "application/json"}, 认证.return_value, 5, 5
    )
    接口.assert_called_once_with(
        "POST", "/", {"Action": "TranslateText", "Version": "2020-06-01"}, {}, {}
    )
    服务.assert_called_once_with(服务配置.return_value, {"translate": 接口.return_value})
    名称, 参数, 正文 = 发送.call_args.args
    assert (名称, 参数) == ("translate", {})
    assert json.loads(正文) == {
        "SourceLanguage": 预期,
        "TargetLanguage": "zh",
        "TextList": ["hello"],
    }
    发送.side_effect = TimeoutError
    assert 火山.火山翻译("id", "key", "hello") is None


def test_腾讯参数和异常边界(monkeypatch):
    class 服务异常(Exception):
        pass

    认证, 请求, 客户端, 服务配置, 连接配置 = Mock(), Mock(), Mock(), Mock(), Mock()
    替身 = {
        "common": SimpleNamespace(credential=SimpleNamespace(Credential=认证)),
        "common.exception.tencent_cloud_sdk_exception": SimpleNamespace(
            TencentCloudSDKException=服务异常
        ),
        "common.profile.client_profile": SimpleNamespace(ClientProfile=服务配置),
        "common.profile.http_profile": SimpleNamespace(HttpProfile=连接配置),
        "tmt.v20180321": SimpleNamespace(
            models=SimpleNamespace(TextTranslateRequest=请求),
            tmt_client=SimpleNamespace(TmtClient=客户端),
        ),
    }
    for 路径, 模块 in 替身.items():
        monkeypatch.setitem(sys.modules, "tencentcloud." + 路径, 模块)
    发送 = 客户端.return_value.TextTranslate
    发送.return_value.to_json_string.return_value = '{"TargetText":"hello"}'
    assert 腾讯.腾讯翻译("id", "key", "你好", "zh", "en") == "hello"
    认证.assert_called_once_with("id", "key")
    assert 连接配置.return_value.endpoint == "tmt.tencentcloudapi.com"
    assert 服务配置.return_value.httpProfile is 连接配置.return_value
    客户端.assert_called_once_with(认证.return_value, "ap-guangzhou", 服务配置.return_value)
    assert json.loads(请求.return_value.from_json_string.call_args.args[0]) == {
        "SourceText": "你好",
        "Source": "zh",
        "Target": "en",
        "ProjectId": 0,
    }
    发送.assert_called_once_with(请求.return_value)
    发送.side_effect = 服务异常()
    assert 腾讯.腾讯翻译("id", "key", "你好") is None
    发送.side_effect = RuntimeError("非 SDK 异常")
    with pytest.raises(RuntimeError, match="非 SDK 异常"):
        腾讯.腾讯翻译("id", "key", "你好")


@pytest.mark.parametrize(
    "适配器,参数,方法",
    [
        (百度.百度翻译, ("id", "key"), "get"),
        (有道.有道翻译, ("id", "key"), "post"),
        (彩云小译.彩云小译翻译, ("token",), "request"),
    ],
)
def test_请求超时返回空值(monkeypatch, 适配器, 参数, 方法):
    请求 = Mock(side_effect=requests.Timeout)
    monkeypatch.setattr(requests, 方法, 请求)
    assert 适配器(*参数, "hello") is None
    请求.assert_called_once()
    assert 请求.call_args.kwargs["timeout"] > 0


def test_有道长文本按原文发送(monkeypatch):
    应答 = Mock()
    应答.json.return_value = {"translation": ["译文"]}
    请求 = Mock(return_value=应答)
    monkeypatch.setattr(requests, "post", 请求)
    原文 = "你好" * 20
    assert 有道.有道翻译("id", "key", 原文, "zh", "en") == "译文"
    assert 请求.call_args.args[0] == "https://openapi.youdao.com/api"
    数据 = 请求.call_args.kwargs["data"]
    assert (数据["q"], 数据["from"], 数据["to"]) == (原文, "zh", "en")
    assert 有道.有道翻译("id", "key", None) is None
    请求.assert_called_once()


def test_必应使用加密连接与显式语言(monkeypatch):
    授权, 返回 = Mock(text="  offline  "), Mock()
    返回.json.return_value = [{"translations": [{"text": "你好"}]}]
    获取, 发送 = Mock(return_value=授权), Mock(return_value=返回)
    monkeypatch.setattr(requests, "get", 获取)
    monkeypatch.setattr(requests, "post", 发送)
    assert 必应免费.必应翻译("hello", "en", "zh") == "你好"
    获取.assert_called_once_with("https://edge.microsoft.com/translate/auth", timeout=10)
    授权.raise_for_status.assert_called_once()
    发送.assert_called_once_with(
        "https://api.cognitive.microsofttranslator.com/translate",
        params={"from": "en", "to": "zh", "api-version": "3.0"},
        headers={"Authorization": "Bearer offline"},
        json=[{"Text": "hello"}],
        timeout=15,
    )
    返回.raise_for_status.assert_called_once()
    返回.raise_for_status.side_effect = requests.HTTPError("服务拒绝")
    with pytest.raises(requests.HTTPError, match="服务拒绝"):
        必应免费.必应翻译("hello")


def test_阿里云免费接口转义参数并保留错误消息(monkeypatch):
    应答 = Mock()
    应答.json.return_value = {"success": False, "message": "暂停服务"}
    请求 = Mock(return_value=应答)
    monkeypatch.setattr(requests, "get", 请求)
    原文 = "a + b & c? #你好"
    assert 阿里云免费.阿里云翻译2(原文) == "暂停服务"
    地址 = urlsplit(请求.call_args.args[0])
    assert (地址.scheme, 地址.netloc) == ("https", "translate.alibaba.com")
    assert parse_qs(地址.query)["query"] == [原文]


@pytest.mark.parametrize(
    "适配器,方法",
    [(DeepL.DeepL翻译, "post"), (搜狗免费.搜狗翻译, "get"), (爱词霸免费.爱词霸翻译, "post")],
)
def test_未找到译文返回空文本(monkeypatch, 适配器, 方法):
    应答 = Mock(text="{}")
    应答.json.return_value = {}
    monkeypatch.setattr(requests, 方法, Mock(return_value=应答))
    assert 适配器("hello") == ""


def test_语音引擎异常后仍会停止(monkeypatch):
    引擎 = Mock()
    引擎.runAndWait.side_effect = RuntimeError("引擎不可用")
    monkeypatch.setitem(sys.modules, "pyttsx3", SimpleNamespace(init=lambda: 引擎))
    with pytest.raises(RuntimeError, match="引擎不可用"):
        朗读模块.speak("你好")
    assert 引擎.method_calls == [call.say("你好"), call.runAndWait(), call.stop()]


@pytest.mark.parametrize("收到停止请求", [True, False])
def test_朗读进程停止或自然完成后回收(monkeypatch, 收到停止请求):
    进程 = Mock()
    进程.is_alive.side_effect = [True, False]
    朗读模块._停止.wait.return_value = 收到停止请求
    # 将监控线程的入口同步运行，避免依靠真实的等待时间。
    线程 = Mock()
    线程.return_value.start.side_effect = lambda: 线程.call_args.kwargs["target"](进程)
    monkeypatch.setattr(朗读模块, "Thread", 线程)
    assert 朗读模块.manage_process(进程) is 线程.return_value
    assert 线程.call_args.kwargs["args"] == (进程,)
    线程.return_value.start.assert_called_once()
    朗读模块._停止.wait.assert_called_once_with(0.05)
    if 收到停止请求:
        进程.terminate.assert_called_once()
    else:
        进程.terminate.assert_not_called()
    进程.join.assert_called_once()


def test_Windows先停止上次朗读(monkeypatch):
    monkeypatch.setattr(朗读模块, "sys", SimpleNamespace(platform="win32"))
    现有监控 = Mock()
    现有监控.is_alive.return_value = True
    monkeypatch.setattr(朗读模块, "_监控", 现有监控)
    进程, 监控 = Mock(), Mock()
    monkeypatch.setattr(朗读模块, "multiprocessing", SimpleNamespace(Process=进程))
    monkeypatch.setattr(朗读模块, "manage_process", 监控)
    朗读模块.朗读("新消息")
    assert 朗读模块._停止.method_calls == [call.set(), call.clear()]
    现有监控.join.assert_called_once()
    进程.assert_called_once_with(target=朗读模块.speak, args=("新消息",))
    进程.return_value.start.assert_called_once()
    监控.assert_called_once_with(进程.return_value)
    assert 朗读模块._监控 is 监控.return_value


def test_macOS以独立参数传递文本_其他系统无操作(monkeypatch):
    命令 = Mock()
    monkeypatch.setitem(sys.modules, "subprocess", SimpleNamespace(run=命令))
    monkeypatch.setattr(朗读模块, "sys", SimpleNamespace(platform="darwin"))
    朗读模块.朗读("-v 示例")
    命令.assert_called_once_with(["say", "--", "-v 示例"], check=True)
    monkeypatch.setattr(朗读模块, "sys", SimpleNamespace(platform="linux"))
    朗读模块.朗读("不会执行")
    命令.assert_called_once()


def _加载调试模块():
    """在独立命名空间执行，避免改动其他测试已导入的 ic。"""
    return runpy.run_path(str(Path(调试.__file__).with_name("调试输出.py")))["ic"]


def test_调试输出按依赖状态选择实现(monkeypatch):
    assert callable(调试.ic)
    替身 = Mock()
    monkeypatch.setitem(sys.modules, "icecream", SimpleNamespace(ic=替身))
    assert _加载调试模块() is 替身
    monkeypatch.setitem(sys.modules, "icecream", None)
    ic = _加载调试模块()
    assert ic() is None
    数据 = object()
    assert ic(数据) is 数据
    assert ic(1, 2) == (1, 2)


def test_调试依赖内部错误保持可见(monkeypatch):
    class 损坏的依赖:
        @property
        def ic(self):
            raise ModuleNotFoundError("缺少内部依赖", name="inner")

    monkeypatch.setitem(sys.modules, "icecream", 损坏的依赖())
    with pytest.raises(ModuleNotFoundError, match="缺少内部依赖"):
        _加载调试模块()
