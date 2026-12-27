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


def test_两个读取入口保留空白和字节编码规则():
    class 自定义文本(str):
        def __getitem__(self, 下标):
            raise AssertionError("字符串子类不应走按首字符判断的分支")

    原文 = '{"订单": [1, true, null, "📦"], "价格": -1.25e2}'
    for 数据 in (
        原文,
        原文 + "\r\n\t ",
        "  \n" + 原文,
        "false",
        '"\\ufeff"',
        "9007199254740993",
        自定义文本(原文),
        原文.encode("utf-8-sig"),
        原文.encode("utf-16"),
        bytearray(原文, "utf-32"),
    ):
        预期 = json.loads(数据)
        assert pyefun.json解析(obj=数据) == 预期
        assert pyefun.json加载(data=数据) == 预期


def test_多余内容和非法空白的报错位置与标准库相同():
    for 数据 in (
        "",
        " \t",
        "\ufeff{}",
        "[]{}",
        '"中文📦"\r\n \ttrue',
        "0\u3000",
        "null\v",
        "true\f",
        "  []  []",
        '{"名字":\n}',
        "[1,]",
    ):
        with pytest.raises(json.JSONDecodeError) as 对照:
            json.loads(数据)
        for 解析 in (pyefun.json加载, pyefun.json解析):
            with pytest.raises(json.JSONDecodeError) as 实际:
                解析(数据)
            assert 实际.value.args == 对照.value.args
            assert vars(实际.value) == vars(对照.value)


@pytest.mark.parametrize("纯英文", [False, True])
def test_紧凑编码失败后仍可处理同一对象(纯英文):
    数据 = []
    数据.append(数据)
    with pytest.raises(ValueError, match="Circular reference"):
        json到文本(数据, ascii编码=纯英文)
    数据.clear()
    共享 = {"中文": float("inf"), 1: float("nan"), None: -0.0}
    数据.extend([共享, 共享])
    assert json到文本(数据, ascii编码=纯英文) == json.dumps(
        数据, ensure_ascii=纯英文, separators=(",", ":")
    )


def test_紧凑与缩进编码交替使用时保留独立选项():
    数据 = {"中文": "</a>&", "地址": ["甲/乙", "😀"]}
    for 缩进 in (0, 2, 0, -1, 4):
        for 纯英文 in (False, True):
            预期 = json.dumps(
                数据,
                ensure_ascii=纯英文,
                indent=缩进 or None,
                separators=(",", ": " if 缩进 else ":"),
            )
            assert json到文本(数据, False, 纯英文, False, 缩进) == 预期
            转义 = 预期.replace("</a>&", r"\u003c/a\u003e\u0026").replace("/", r"\/")
            assert json到文本(数据, True, 纯英文, True, 缩进) == 转义
