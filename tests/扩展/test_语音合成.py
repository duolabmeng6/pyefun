"""语音合成只用内存替身，禁止向外部厂商发送文本。"""

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pyefun import 人工智能 as ai


def test_合成字节和指定音色的文件(tmp_path):
    引擎 = Mock()
    引擎.speak.return_value.bytes.return_value = b"audio"
    assert ai.文字转语音("你好", 引擎=引擎, speed=1.1) == b"audio"
    引擎.speak.assert_called_once_with("你好", speed=1.1)
    客户端 = Mock()
    客户端.speaker.return_value = 引擎
    路径 = ai.文字转语音("欢迎", tmp_path / "旁白.mp3", 引擎=客户端, 音色="甲")
    客户端.speaker.assert_called_once_with("甲")
    assert 路径.is_absolute() and 路径.read_bytes() == b"audio"


def test_合成前先检查输出路径避免重复计费(tmp_path):
    文件 = tmp_path / "原声.wav"
    文件.write_bytes(b"old")
    引擎 = Mock()
    with pytest.raises(FileExistsError):
        ai.文字转语音("内容", 文件, 引擎=引擎)
    with pytest.raises(FileNotFoundError):
        ai.文字转语音("内容", tmp_path / "缺目录" / "旁白.wav", 引擎=引擎)
    with pytest.raises(ValueError):
        ai.文字转语音("   ", 引擎=引擎)
    with pytest.raises(TypeError):
        ai.文字转语音("内容", 引擎=object(), 音色="未注册")
    引擎.speak.assert_not_called()
    assert 文件.read_bytes() == b"old"


@pytest.mark.parametrize("数据", [b"", "", None])
def test_空响应不留下文件(tmp_path, 数据):
    引擎 = Mock()
    引擎.speak.return_value.bytes.return_value = 数据
    with pytest.raises(ValueError, match="音频"):
        ai.文字转语音("内容", tmp_path / "空文件.wav", 引擎=引擎)
    assert not list(tmp_path.iterdir())


def test_上游异常不重试并清理目录(tmp_path):
    引擎 = Mock()
    引擎.speak.side_effect = TimeoutError
    with pytest.raises(TimeoutError):
        ai.文字转语音("内容", tmp_path / "未完成.wav", 引擎=引擎)
    引擎.speak.assert_called_once_with("内容")
    assert not list(tmp_path.iterdir())


def test_按需导入和厂商参数(monkeypatch):
    monkeypatch.setitem(sys.modules, "voice_hub", None)
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[tts\]"):
        ai.创建语音引擎("智谱", "测试")
    with pytest.raises(ValueError, match="厂商"):
        ai.创建语音引擎("未支持", "测试")
    with pytest.raises(ValueError, match="密钥"):
        ai.创建语音引擎("智谱", " ")
    工厂 = Mock()
    模块 = SimpleNamespace(GLMTTS=工厂, Client=Mock())
    monkeypatch.setitem(sys.modules, "voice_hub", 模块)
    旁白 = ai.创建语音引擎("智谱", "测试", speed=1.1)
    工厂.assert_called_once_with(api_key="测试", speed=1.1)
    客户端 = ai.创建语音客户端({"甲": 旁白, "乙": 旁白}, 默认音色="乙")
    assert 客户端.add_speaker.call_count == 2
    客户端.set_default.assert_called_once_with("乙")
    with pytest.raises(ValueError):
        ai.创建语音客户端({})
    with pytest.raises(ValueError):
        ai.创建语音客户端({"甲": 旁白, " 甲": 旁白})
    with pytest.raises(TypeError):
        ai.创建语音客户端({"甲": object()})
