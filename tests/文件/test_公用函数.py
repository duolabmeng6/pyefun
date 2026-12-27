"""异常装饰器、中文提示和延迟加载。"""

import inspect
import json
import traceback

import pytest

from pyefun.核心支持库 import 公用函数 as 公用


@pytest.mark.parametrize("级别", [0, 1, 2])
def test_装饰器保留签名及异常输出级别(monkeypatch, capsys, 级别):
    monkeypatch.setattr(公用, "异常显示信息", 2)
    公用.设置_异常处理_显示信息(显示信息=级别)

    @公用.异常处理返回类型逻辑型
    def 除法(除数: int = 2) -> float:
        """计算商。"""
        return 4 / 除数

    assert 除法.__name__ == "除法"
    assert 除法.__doc__ == "计算商。"
    assert inspect.signature(除法) == inspect.signature(除法.__wrapped__)
    assert 除法() == 2
    assert 除法(除数=0) is False
    输出 = capsys.readouterr().out
    assert ("函数异常 除法" in 输出) is (级别 > 0)
    assert (公用.报错_除零 in 输出) is (级别 == 2)
    assert (公用.报错_层级 in 输出) is (级别 == 2)


def test_不吞掉中断():
    @公用.异常处理返回类型逻辑型
    def 中断():
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        中断()


def test_根据异常自身回溯生成信息():
    assert 公用.报错信息(ValueError("参数")) == ["ValueError：参数"]
    with pytest.raises(KeyError) as 捕获:
        {}["不存在"]
    各行 = 公用.报错信息(捕获.value)
    assert "不存在" in 各行[0] and __file__ in 各行[1]
    帧 = traceback.FrameSummary("示例", 5, "调用", line="a()")
    结果 = 公用.提取([帧])[0]
    assert isinstance(结果, 公用.层信息)
    assert (结果.行号, 结果.内容, 结果.文件名) == (5, "a()", "示例")


@pytest.mark.parametrize(
    "类型, 原信息, 提示",
    [
        ("NameError", "name 'key' is not defined", "请先定义‘key’再使用"),
        ("RecursionError", "", 公用.报错_递归),
        (
            "UnboundLocalError",
            "local variable 'x' referenced before assignment",
            "请先对本地变量‘x’赋值再引用",
        ),
        (
            "UnboundLocalError",
            "cannot access local variable 'x' where it is not associated with a value",
            "请先对本地变量‘x’赋值再引用",
        ),
        ("TypeError", 'can only concatenate str (not "int") to str', "字符串只能拼接字符串"),
        ("TypeError", "'int' object is not subscriptable", "整数变量不支持按索引取项"),
        ("TypeError", "f() missing 1 required positional argument: 'a'", "函数“f()”需要“a”参数"),
        ("IndexError", "list index out of range", 公用.报错_列表索引),
        ("AttributeError", "__enter__", 公用.参考_enter),
        ("AttributeError", "'bool' object has no attribute 'x'", "真假变量没有属性‘x’"),
        ("FileNotFoundError", "[Errno 2] No such file or directory: 'a'", "没找到文件或路径：‘a’"),
        ("ModuleNotFoundError", "No module named 'abc'", "没找到模块：‘abc’"),
    ],
)
def test_异常提示(类型, 原信息, 提示):
    assert 提示 in 公用.提示(类型, 原信息)
    assert 公用.类型中文化("自定义") == "自定义"


def test_异常提示保留长消息及多行匹配顺序():
    字段 = str([f"field_{i:04d}" for i in range(500)])
    for 类型 in ("TypeError", "AttributeError"):
        assert 公用.提示(类型=类型, 原信息=字段) == 类型 + "：" + 字段
    缺参 = "run() missing 1 required positional argument: 'n'"
    取项 = "'int' object is not subscriptable"
    assert 公用.提示("TypeError", 取项 + "\n" + 字段) == "整数变量不支持按索引取项"
    assert 公用.提示("TypeError", 缺参 + "\n" + 取项) == "整数变量不支持按索引取项"
    assert 公用.提示("TypeError", 字段 + "\n" + 缺参) == "TypeError：" + 字段 + "\n" + 缺参
    assert (
        公用.提示("TypeError", 缺参 + "\n" + 缺参)
        == "函数“run()”需要“n”参数\n函数“run()”需要“n”参数"
    )
    assert (
        公用.提示("AttributeError", 字段 + "\n'bool' object has no attribute 'x'")
        == "真假变量没有属性‘x’"
    )


def test_异常提示尊重文本子类的引号判断():
    class 自定义消息(str):
        def __contains__(self, 片段):
            assert 片段 == "'"
            return False

    for 类型, 信息 in (
        ("TypeError", "'int' object is not subscriptable"),
        ("AttributeError", "'bool' object has no attribute 'x'"),
    ):
        assert 公用.提示(类型, 自定义消息(信息)) == 类型 + "：" + 信息


def test_动态导包和缺失依赖(monkeypatch, capsys):
    assert 公用._动态导包("json") is json
    assert 公用._动态导包("json.decoder") is json.decoder
    with pytest.raises(ModuleNotFoundError):
        公用._动态导包("pyefun_missing_for_test", "示例包")
    assert "pip install 示例包" in capsys.readouterr().out

    def 缺少内部依赖(包名):
        raise ModuleNotFoundError(name="内部依赖")

    monkeypatch.setattr(公用, "import_module", 缺少内部依赖)
    with pytest.raises(ModuleNotFoundError):
        公用._动态导包("某模块")
    assert capsys.readouterr().out == ""
