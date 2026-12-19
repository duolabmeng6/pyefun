"""锁定历史核心声明和关键字，检查真实 Python 导入行为。"""

import importlib
import inspect
import json
from pathlib import Path

import pyefun as ef

旧版 = json.loads(
    (Path(__file__).resolve().parents[1] / "docs/技术资料/旧版接口.json").read_text("utf-8")
)


def test_星号导入和版本():
    命名空间 = {}
    exec("from pyefun import *", 命名空间)
    命名空间.pop("__builtins__")
    assert set(命名空间) == set(ef.__all__)
    assert len(set(ef.__all__)) == len(ef.__all__)
    assert {"os", "requests", "sys", "time", "json"}.isdisjoint(命名空间)
    assert 命名空间["取整"](-7.8) == -7
    assert ef.__version__.startswith("2.")


def test_旧接口仍可导入():
    for 路径, 声明 in 旧版.items():
        if not 路径.startswith("pyefun/核心"):
            continue
        模块 = importlib.import_module(路径[:-3].replace("/", "."))
        for 名称, 旧参数 in 声明.items():
            类名, _, 方法 = 名称.partition(".")
            对象 = getattr(模块, 类名)
            if not 方法:
                assert 类名 in ef.__all__
                assert inspect.getdoc(对象)
                if not (类名 == "json到文本" and "类型转换" in 路径):
                    assert getattr(ef, 类名) is 对象
            elif 名称 == "ehttp响应类.Response":
                # 旧实例属性一直覆盖同名方法，以真实访问方式检查。
                标记 = object()
                assert 对象(标记).Response is 标记
                continue
            else:
                对象 = getattr(对象, 方法)
                if isinstance(对象, property):
                    对象 = 对象.fget
            if 旧参数:
                参数 = [
                    p.name
                    for p in inspect.signature(对象).parameters.values()
                    if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)
                ]
                assert 参数[: len(旧参数)] == 旧参数, (名称, 旧参数, 参数)


def test_文件关键字与中文文档(tmp_path):
    from pyefun.文件 import 写到文件
    from pyefun.文本 import 取文本左边

    assert 写到文件 is ef.写到文件
    assert "覆盖" in inspect.getdoc(写到文件)
    文件 = tmp_path / "中文.txt"
    assert 写到文件(文件名=文件, 欲写入文件的数据="甲乙")
    assert 取文本左边(ef.读入文本(文件), 1) == "甲"
    assert ef.json到文本({"汉": 1}) == '{"汉":1}'


def test_历史数据库模块导入():
    import pyefun.数据库.sqlite工具类 as 原模块
    from pyefun.数据库 import SQLite数据库

    assert inspect.ismodule(原模块)
    assert SQLite数据库 is 原模块.sqlite工具类


def test_运行时类型可解析():
    from typing import get_type_hints

    for 名称 in ef.__all__:
        对象 = getattr(ef, 名称)
        if inspect.isfunction(对象):
            get_type_hints(对象)
        if inspect.isclass(对象):
            for 方法 in vars(对象).values():
                if inspect.isfunction(方法):
                    get_type_hints(方法)


def test_领域和根包按相同顺序导出同一对象():
    领域 = [ef.基础, ef.文本, ef.时间, ef.文件, ef.系统, ef.网络, ef.数据处理, ef.并发]
    assert ef.__all__ == [名称 for 模块 in 领域 for 名称 in 模块.__all__]
    for 模块 in 领域:
        for 名称 in 模块.__all__:
            assert getattr(ef, 名称) is getattr(模块, 名称)
    # 同时捕获根包显式导入后未在领域公开的遗漏。
    assert {
        名称
        for 名称, 值 in vars(ef).items()
        if not 名称.startswith("_") and not inspect.ismodule(值)
    } == set(ef.__all__) - {"异常显示信息"}
