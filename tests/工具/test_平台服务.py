"""使用模拟客户端和临时目录检查服务请求格式，不连接服务或启动系统应用。"""

import plistlib
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, call
from xmlrpc.client import Binary

import pytest

from pyefun.模块 import aria2文件下载 as 下载
from pyefun.模块 import 文件下载
from pyefun.模块 import 苹果系统操作 as 苹果
from pyefun.模块.邮件 import 发送邮件
from pyefun.模块.钉钉机器人 import 钉钉机器人


def test_aria2连接(monkeypatch):
    后端 = Mock()
    monkeypatch.setattr(下载.xmlrpclib, "ServerProxy", 后端)
    客户端 = 下载.Aria2Rpc()
    assert 客户端.connect() is 客户端.connect() is 后端.return_value
    后端.assert_called_once_with("http://127.0.0.1:6800/rpc", allow_none=True)
    查询 = getattr(后端.return_value, "aria2.getVersion")
    查询.side_effect = [{"version": "1"}, ConnectionError()]
    assert 客户端.ping() is True and 客户端.ping() is False
    下载.发起下载("", "测试", URL="源", 文件名="文件")
    getattr(后端.return_value, "aria2.addUri").assert_called_once_with(
        "token:测试", ["源"], {"out": "文件"}, None
    )


@pytest.mark.parametrize(
    ("入口", "方法", "参数"),
    [
        ("list_methods", "system.listMethods", ()),
        ("remove", "aria2.remove", ("任务",)),
        ("pause", "aria2.pause", ("任务",)),
        ("un_pause", "aria2.unpause", ("任务",)),
        ("tell_status", "aria2.tellStatus", ("任务",)),
        ("tell_active", "aria2.tellActive", (["gid"],)),
        ("tell_waiting", "aria2.tellWaiting", (2, 5, ["gid"])),
        ("tell_stopped", "aria2.tellStopped", (4, 7, ["status"])),
        ("remove_result", "aria2.removeDownloadResult", ("任务",)),
        ("purge_result", "aria2.purgeDownloadResult", ()),
        ("purge_result", "aria2.removeDownloadResult", ("任务",)),
        ("get_version", "aria2.getVersion", ()),
        ("get_global_option", "aria2.getGlobalOption", ()),
    ],
)
def test_aria2方法(入口, 方法, 参数):
    客户端 = 下载.Aria2Rpc()
    客户端.server = Mock()
    远程 = getattr(客户端.server, 方法)
    assert getattr(客户端, 入口)(*参数) is 远程.return_value
    远程.assert_called_once_with(*参数)


def test_aria2省略选项仍能插队(tmp_path):
    客户端 = 下载.Aria2Rpc()
    客户端.server = Mock()
    文件 = tmp_path / "源"
    文件.write_bytes(b"file-data")
    客户端.add_uri("源", position=0)
    客户端.add_meta_link(str(文件), position=1)
    客户端.add_torrent(str(文件), position=2)
    客户端.add_torrent(str(文件), options={"pause": "true"})
    getattr(客户端.server, "aria2.addUri").assert_called_once_with(["源"], {}, 0)
    内容 = Binary(b"file-data")
    getattr(客户端.server, "aria2.addMetalink").assert_called_once_with(内容, {}, 1)
    assert getattr(客户端.server, "aria2.addTorrent").call_args_list == [
        call(内容, [], {}, 2),
        call(内容, [], {"pause": "true"}, None),
    ]


def test_aria2文件参数(tmp_path):
    文件 = tmp_path / "源"
    文件.write_bytes(b"file-data")
    客户端 = 下载.Aria2Rpc()
    客户端.server = Mock()
    选项 = {"out": "下载"}
    客户端.add_torrent(文件, "源", 选项, 2)
    客户端.add_meta_link(文件, 选项, 3)
    getattr(客户端.server, "aria2.addTorrent").assert_called_once_with(
        Binary(b"file-data"), ["源"], 选项, 2
    )
    getattr(客户端.server, "aria2.addMetalink").assert_called_once_with(
        Binary(b"file-data"), 选项, 3
    )


def test_进度条下载(tmp_path, monkeypatch):
    客户端 = MagicMock()
    响应 = 客户端.return_value.__enter__.return_value
    响应.headers = {"content-length": "7"}
    响应.iter_content.return_value = [b"abc", b"", b"defg"]
    monkeypatch.setattr("requests.get", 客户端)
    路径 = tmp_path / "结果"
    monkeypatch.setitem(sys.modules, "tqdm", None)
    assert 文件下载.下载文件进度条("模拟", 路径) is False
    客户端.assert_not_called()
    assert not 路径.exists()
    进度模块 = MagicMock()
    monkeypatch.setitem(sys.modules, "tqdm", 进度模块)
    assert 文件下载.下载文件进度条("模拟", 路径)
    assert 路径.read_bytes() == b"abcdefg"
    进度条 = 进度模块.tqdm.return_value.__enter__.return_value
    assert 进度条.total == 7
    assert 进度条.update.call_args_list == [call(3), call(4)]
    响应.raise_for_status.assert_called_once_with()


def test_邮件格式(monkeypatch):
    库 = Mock()
    monkeypatch.setitem(sys.modules, "zmail", 库)
    发送 = 库.server.return_value.send_mail
    发送.side_effect = [True, False, ConnectionError()]
    assert 发送邮件("发件", "模拟", "收件", "标题", "正文")
    发送.assert_called_with("收件", {"subject": "标题", "content_text": "正文"}, timeout=15)
    assert not 发送邮件("发件", "模拟", "收件", "标题", "正文", True)
    发送.assert_called_with("收件", {"subject": "标题", "content_html": "正文"}, timeout=15)
    assert not 发送邮件("发件", "模拟", "收件", "标题", "正文")


def test_钉钉消息(monkeypatch):
    库 = Mock()
    monkeypatch.setitem(sys.modules, "dingtalkchatbot.chatbot", 库)
    钉钉机器人("模拟")
    库.DingtalkChatbot.assert_called_once_with("模拟")
    实例 = 钉钉机器人("模拟", "签名")
    库.DingtalkChatbot.assert_called_with("模拟", secret="签名")
    客户端 = 库.DingtalkChatbot.return_value
    实例.发送文本消息("正文")
    实例.发送链接消息("正文", "标题", "链接", "图片")
    实例.发送markdown消息("正文")
    实例.发送图片消息("图片")
    实例.整体跳转消息类型("标题", "正文", "链接")
    客户端.send_text.assert_called_once_with(msg="正文")
    客户端.send_link.assert_called_once_with(
        title="标题", text="正文", message_url="链接", pic_url="图片"
    )
    客户端.send_markdown.assert_called_once_with(title="markdown", text="正文")
    客户端.send_image.assert_called_once_with("图片")
    客户端.send_action_card.assert_called_once_with(库.ActionCard.return_value)
    库.CardItem.assert_called_once_with(title="查看详情", url="链接")


@pytest.fixture
def 系统(monkeypatch):
    后端 = Mock()
    后端.run.return_value = SimpleNamespace(returncode=0, stdout="Dark\n")
    monkeypatch.setattr(苹果, "subprocess", 后端)
    return 后端.run


def test_苹果信息与访达(系统, tmp_path):
    assert 苹果.苹果系统检查是否为夜间模式()
    系统.return_value.stdout = "Light"
    assert not 苹果.苹果系统检查是否为夜间模式()
    for 查询, 字段 in [
        (苹果.显示系统信息, "system info"),
        (苹果.获取系统ip, "IPv4 address"),
        (苹果.获取系统cpu信息, "CPU type"),
    ]:
        系统.return_value.stdout = 字段
        assert 查询() == 字段
        assert 字段 in 系统.call_args.args[0][2]
    苹果.打开访达(tmp_path)
    系统.assert_called_with(["open", tmp_path], check=True)
    苹果.打开访达下载目录()
    系统.assert_called_with(["open", Path.home() / "Downloads"], check=True)
    苹果.启动MacOS软件("带 空格.app")
    系统.assert_called_with(["open", "-n", "-a", "带 空格.app"], check=True)
    苹果.文本朗读('单独"参数')
    assert 系统.call_args.args[0][-1] == '单独"参数'
    苹果.系统对话框("标题", "提示内容")
    assert 系统.call_args.args[0][-2:] == ["标题", "提示内容"]


def test_截图路径清理(系统, tmp_path, monkeypatch):
    原始 = 苹果.NamedTemporaryFile
    monkeypatch.setattr(苹果, "NamedTemporaryFile", lambda **kw: 原始(dir=tmp_path, **kw))
    assert 苹果.系统截图() == (False, None)
    assert not any(tmp_path.iterdir())
    系统.side_effect = OSError()
    with pytest.raises(OSError):
        苹果.系统截图()
    assert not any(tmp_path.iterdir())

    def 模拟截图(参数):
        assert 参数[-1].parent == tmp_path
        参数[-1].write_bytes(b"image")
        return SimpleNamespace(returncode=0)

    系统.side_effect = 模拟截图
    成功, 路径 = 苹果.系统截图()
    assert 成功 and Path(路径).read_bytes() == b"image"


def test_配置仅写临时目录(系统, tmp_path, monkeypatch):
    monkeypatch.setattr(苹果, "_配置路径", lambda _: tmp_path / "测试.plist")
    苹果.使用plist文件设置开机自启动项("示例 & 工具", "工作目录", "测试")
    文件 = tmp_path / "测试.plist"
    内容 = plistlib.loads(文件.read_bytes())
    assert 内容["ProgramArguments"] == ["示例 & 工具"]
    assert 内容["WorkingDirectory"] == "工作目录"
    苹果.删除开机自启动项的plist文件("测试")
    assert not 文件.exists()
    苹果.设置开机自启动项("示例")
    assert 系统.call_args.args[0][-1] == "示例"
    苹果.取消开机自启动项("示例")
    assert 系统.call_args.args[0][-1] == "示例"
    苹果.启动服务("示例")
    assert 系统.call_args.args[0][-2:] == ["start", "示例"]
    苹果.停止服务("示例")
    assert 系统.call_args.args[0][-2:] == ["stop", "示例"]


def test_配置路径校验(monkeypatch, tmp_path):
    monkeypatch.setattr(苹果.Path, "home", classmethod(lambda cls: tmp_path))
    assert 苹果._配置路径("样例").is_relative_to(tmp_path)
    with pytest.raises(ValueError):
        苹果._配置路径("../越界")
