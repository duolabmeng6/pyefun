"""检查紧凑 JSON 的输出、转义和解码。"""

import json
import sys

import pytest

import pyefun
from pyefun.核心易函数支持库.json函数 import json到文本, json加载


def test_根包默认输出不依赖_ujson(monkeypatch):
    monkeypatch.setitem(sys.modules, "ujson", None)
    assert pyefun.json到文本({"a": 1, "b": 2}) == '{"a":1,"b":2}'
    数据 = {"链接": "<中文>/&", "是否": True, "列表": [None, 2]}
    文本 = json到文本(数据)
    assert 文本 == r'{"链接":"\u003c中文\u003e\/\u0026","是否":true,"列表":[null,2]}'
    assert json加载(文本) == 数据
    assert json加载(文本.encode()) == 数据


def test_各项转义可单独关闭():
    assert json到文本("中文", ascii编码=True) == r'"\u4e2d\u6587"'
    assert json到文本("<&>/", html编码=False) == r'"<&>\/"'
    assert json到文本("<&>/", 斜杠转义=False) == r'"\u003c\u0026\u003e/"'
    assert json到文本({"中": 1}, 缩进=2) == '{\n  "中": 1\n}'
    原文 = r"\/\u003c<&>"
    assert json加载(json到文本(原文)) == 原文


def test_错误可见():
    with pytest.raises(json.JSONDecodeError):
        json加载("{")
    with pytest.raises(TypeError):
        json到文本({1, 2})
