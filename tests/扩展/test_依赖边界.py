"""依赖存在时核对适配器及本地数据转换，不发出外部请求。"""

import sys
from unittest.mock import MagicMock, Mock

import pytest


def test_MongoEngine映射():
    mongo = pytest.importorskip("mongoengine")
    from pyefun.数据库 import mongo数据库

    class 书目(mongo数据库.Document):
        名称 = mongo.StringField()

    assert 书目(名称="甲").to_mongo()["名称"] == "甲"


def test_Peewee内存表():
    pytest.importorskip("peewee")
    from pyefun.数据库 import peeweeUtil as orm

    引擎 = orm.SqliteDatabase(":memory:")

    class 书目(orm.Model):
        名称 = orm.CharField()

        class Meta:
            database = 引擎

    with 引擎:
        书目.create_table()
        书目.create(名称="甲")
        assert 书目.get().名称 == "甲"


def test_MySQL连接失败(monkeypatch):
    驱动 = pytest.importorskip("pymysql")
    from pyefun.数据库.mysql数据库 import 连接Mysql

    monkeypatch.setattr(驱动, "connect", Mock(return_value=None))
    assert 连接Mysql("localhost", "", "", "", 3306) is False


def test_模型读取标签并拒绝损坏图片(tmp_path, monkeypatch):
    pytest.importorskip("cv2")
    from pyefun.人工智能.ONNX分类模型推理 import 分类模型

    运行时 = Mock()
    monkeypatch.setitem(sys.modules, "onnxruntime", 运行时)
    标签 = tmp_path / "标签.txt"
    标签.write_text("猫\n狗", encoding="utf-8")
    模型 = 分类模型("示例.onnx", str(标签))
    运行时.InferenceSession.assert_called_once_with("示例.onnx")
    assert 模型.标签数据 == ["猫", "狗"]
    with pytest.raises(ValueError, match="无法解码"):
        模型.预测(str(标签))


def test_下载与鼠标释放(tmp_path, monkeypatch):
    pytest.importorskip("selenium")
    from pyefun.seleniumUtil import seleniumUtil as 接口

    monkeypatch.chdir(tmp_path)
    请求 = MagicMock()
    monkeypatch.setattr(接口.requests, "get", 请求)
    请求.return_value.__enter__.return_value.iter_content.return_value = [b"a", b"b"]
    assert 接口.下载文件("https://example.org/a.dat?lang=zh") == "a.dat"
    assert (tmp_path / "a.dat").read_bytes() == b"ab"
    请求.side_effect = 接口.requests.RequestException()
    assert 接口.下载文件("https://example.org/b.dat") is None
    with pytest.raises(ValueError):
        接口.下载文件("https://example.org/")
    链 = Mock()
    monkeypatch.setattr(接口, "ActionChains", Mock(return_value=链))
    客户端 = 接口.浏览器类()
    客户端.浏览器 = Mock()
    assert 客户端.鼠标抬起() is True
    链.release.return_value.perform.assert_called_once_with()
