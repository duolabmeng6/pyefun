"""以驱动、HTTP 和命令替身验证浏览器启动参数及媒体处理的边界。"""

import json
import os
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest
import requests

from pyefun.ffmpeg import ffmpeg as 媒体


@pytest.fixture
def 浏览器(monkeypatch):
    """隔离所有浏览器工厂和节点查询，平台分支仅影响被测模块。"""
    pytest.importorskip("selenium")
    from pyefun.seleniumUtil import browserUtil as 工具

    monkeypatch.setattr(工具, "webdriver", Mock())
    monkeypatch.setattr(工具, "Service", Mock())
    monkeypatch.setattr(工具, "chromeDriverPath", "")
    monkeypatch.setattr(工具, "chromeBinaryLocation", "")
    monkeypatch.setattr(
        工具, "requests", SimpleNamespace(get=Mock(), RequestException=requests.RequestException)
    )
    monkeypatch.setattr(
        工具,
        "os",
        SimpleNamespace(name="posix", path=os.path, X_OK=os.X_OK, access=Mock(return_value=True)),
    )
    return 工具


def test_远程和本地浏览器参数(浏览器):
    驱动 = 浏览器.webdriver
    地址 = "https://example.invalid/wd/hub"
    assert 浏览器.浏览器_获取远程chrome(地址) is 驱动.Remote.return_value
    驱动.Remote.assert_called_once_with(
        command_executor=地址, options=驱动.ChromeOptions.return_value
    )
    assert 浏览器.浏览器_获取本地Firefox() is 驱动.Firefox.return_value
    驱动.FirefoxOptions.return_value.add_argument.assert_called_once_with("--headless")
    驱动.Firefox.assert_called_once_with(options=驱动.FirefoxOptions.return_value)
    assert 浏览器.浏览器_获取本地chrome() is 驱动.Chrome.return_value
    驱动.Chrome.assert_called_once_with()
    assert 浏览器.取md5("abc") == "900150983cd24fb0d6963f7d28e17f72"


def test_就绪要求服务明确返回真(浏览器):
    获取 = 浏览器.requests.get
    获取.return_value.json.side_effect = [
        {"value": {"ready": True}},
        {"value": {"ready": "true"}},
        {"value": None},
        ValueError("无效响应"),
    ]
    assert 浏览器.浏览器_是否就绪("https://example.invalid/grid/")
    获取.assert_called_once_with("https://example.invalid/grid/status", timeout=5)
    for _ in range(3):
        assert not 浏览器.浏览器_是否就绪()
    获取.return_value.raise_for_status.side_effect = requests.HTTPError()
    assert not 浏览器.浏览器_是否就绪()
    获取.side_effect = requests.Timeout()
    assert not 浏览器.浏览器_是否就绪()


def test_最大化仅在驱动异常时降级(浏览器):
    驱动 = Mock()
    浏览器.浏览器窗口最大化(驱动)
    驱动.maximize_window.assert_called_once()
    驱动.set_window_size.assert_not_called()
    驱动.maximize_window.side_effect = 浏览器.WebDriverException()
    浏览器.浏览器窗口最大化(驱动)
    驱动.set_window_size.assert_called_once_with(1920, 1080)


def test_函数计算环境路径和启动(浏览器, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert 浏览器.get_path_exists(["缺失", str(tmp_path), "."]) == str(tmp_path)
    assert 浏览器.get_path_exists(["缺失"]) == ""
    # 只允许从本次测试的临时目录查找，不读取宿主机 /opt。
    monkeypatch.setattr(
        浏览器.os,
        "path",
        SimpleNamespace(exists=lambda p: not os.path.isabs(p) and os.path.exists(p)),
    )
    with pytest.raises(FileNotFoundError, match="chromedriver"):
        浏览器.浏览器_函数计算环境初始化()
    目录 = tmp_path / "chrome86"
    目录.mkdir()
    驱动 = 目录 / "chromedriver"
    程序 = 目录 / "headless-chromium"
    驱动.touch()
    with pytest.raises(FileNotFoundError, match="headless-chromium"):
        浏览器.浏览器_函数计算环境初始化()
    assert 浏览器.chromeDriverPath == ""
    程序.touch()
    浏览器.os.access.return_value = False
    with pytest.raises(PermissionError, match="chromedriver"):
        浏览器.浏览器_函数计算环境初始化()
    浏览器.os.access.return_value = True
    assert 浏览器.浏览器_函数计算环境初始化() == "浏览器环境初始化完成"
    assert 浏览器.浏览器_函数计算环境初始化() == "浏览器环境已加载"
    assert 浏览器.浏览器_自动获取chrome() is 浏览器.webdriver.Chrome.return_value
    浏览器.Service.assert_called_once_with(str(驱动.resolve()))
    选项 = 浏览器.webdriver.ChromeOptions.return_value
    assert 选项.binary_location == str(程序.resolve())
    选项.add_argument.assert_has_calls([call("--headless"), call("--window-size=1366,768")])
    浏览器.webdriver.Chrome.assert_called_once_with(
        service=浏览器.Service.return_value, options=选项
    )


def test_输出与平台分支(浏览器, monkeypatch, capsys):
    日志 = Mock()
    monkeypatch.setattr(浏览器, "logger", 日志)
    浏览器.输出("记录")
    日志.info.assert_called_once_with("记录")
    浏览器.os.name = "nt"
    assert 浏览器.浏览器_函数计算环境初始化() is False
    浏览器.输出("打印")
    assert capsys.readouterr().out == "打印\n"
    assert 浏览器.浏览器_自动获取chrome() is 浏览器.webdriver.Chrome.return_value
    浏览器.webdriver.Chrome.assert_called_once_with()
    浏览器.Service.assert_not_called()


@pytest.fixture
def 命令(monkeypatch):
    """替换整个 subprocess 引用，任何测试路径都不会启动进程。"""
    工具 = Mock(CalledProcessError=subprocess.CalledProcessError)
    monkeypatch.setattr(媒体, "subprocess", 工具)
    monkeypatch.setattr(媒体, "shutil", SimpleNamespace(which=lambda _: "ffmpeg"))
    return 工具


def test_探测输出和命令解析(命令, capsys):
    命令.run.return_value = SimpleNamespace(stdout="流信息", stderr="格式")
    媒体.获取_视频_信息("片 段.mp4")
    命令.run.assert_called_once_with(
        ["ffprobe", "-i", "片 段.mp4"], capture_output=True, text=True, check=True
    )
    assert capsys.readouterr().out == "流信息格式\n"
    assert 媒体.运行2('ffprobe "片 段.mp4" "|"') == "流信息"
    命令.run.assert_called_with(
        ["ffprobe", "片 段.mp4", "|"], capture_output=True, text=True, check=True
    )


def test_兼容空调用和备用程序(命令, monkeypatch):
    媒体.视频_删除音频()
    with pytest.raises(ValueError):
        媒体.视频_删除音频("输入.mp4")
    with pytest.raises(ValueError):
        媒体.minNums("00", "01:00")
    命令.run.assert_not_called()
    monkeypatch.setattr(媒体.shutil, "which", lambda _: None)
    monkeypatch.setitem(
        sys.modules, "imageio_ffmpeg", SimpleNamespace(get_ffmpeg_exe=lambda: "备用程序")
    )
    媒体.音频_MP3转WAV("源.mp3", "成品.wav")
    命令.run.assert_called_once_with(
        ["备用程序", "-nostdin", "-n", "-i", "源.mp3", "成品.wav"], check=True
    )


def test_双片顺序和补静音(命令):
    音频 = {"codec_type": "audio"}
    视频 = {"codec_type": "video", "width": 32, "height": 16, "avg_frame_rate": "25/1"}
    命令.check_output.side_effect = [
        json.dumps({"streams": [视频], "format": {"duration": "1.25"}}),
        json.dumps({"streams": [dict(视频, width=64, duration="3"), 音频]}),
    ]
    媒体.视频_合成单个("主片.mp4", "片头.mp4", "成品.mp4")
    参数 = 命令.run.call_args.args[0]
    assert 参数[3:7] == ["-i", "片头.mp4", "-i", "主片.mp4"]
    滤镜 = 参数[参数.index("-filter_complex") + 1]
    assert "scale=64:16,setsar=1,fps=25.0" in 滤镜
    assert "anullsrc=r=48000:cl=stereo,atrim=duration=1.25" in 滤镜
    assert "concat=n=2:v=1:a=1" in 滤镜
    assert 参数[-5:] == ["-map", "[video]", "-map", "[audio]", "成品.mp4"]


def test_横线开头的相对文件名仍按输入输出路径传递(命令):
    命令.check_output.return_value = json.dumps(
        {"streams": [{"codec_type": "video", "width": 16, "height": 16, "duration": "1"}]}
    )
    媒体.视频_合成单个("-正片.mp4", "--片头.mp4", "-回放 一.mp4")
    assert [调用.args[0][-2:] for 调用 in 命令.check_output.call_args_list] == [
        ["-i", "--片头.mp4"],
        ["-i", "-正片.mp4"],
    ]
    参数 = 命令.run.call_args.args[0]
    assert 参数[3:7] == ["-i", "--片头.mp4", "-i", "-正片.mp4"]
    assert 参数[-2:] == ["--", "-回放 一.mp4"]


def test_多片筛选排序及无视频异常(命令, tmp_path):
    目标 = tmp_path / "1.mp4"
    目标.touch()
    with pytest.raises(ValueError, match="没有 MP4"):
        媒体.视频_合成多个(tmp_path, 目标)
    素材 = [tmp_path / 文件名 for 文件名 in ["2.mp4", "10.MP4", "片尾.mp4"]]
    for 文件 in 素材:
        文件.touch()
    命令.check_output.return_value = b'{"streams":[]}'
    with pytest.raises(ValueError, match="找不到视频流"):
        媒体.视频_合成多个(tmp_path, 目标)
    命令.run.assert_not_called()
    命令.check_output.return_value = json.dumps(
        {"streams": [{"codec_type": "video", "width": 16, "height": 16, "duration": "1"}]}
    )
    with pytest.raises(subprocess.CalledProcessError) as 错误:
        媒体.视频_合成多个(tmp_path, 目标)
    命令.run.assert_not_called()
    目标.unlink()
    媒体.视频_合成多个(tmp_path, 目标)
    参数 = 命令.run.call_args.args[0]
    assert 参数 == 错误.value.cmd
    assert 参数[4:9:2] == [str(文件) for 文件 in 素材]
    assert "concat=n=3:v=1:a=0" in 参数[参数.index("-filter_complex") + 1]
    assert 参数[-3:] == ["-map", "[video]", str(目标)]
