"""通过临时文件和进程内对象核验 ubelt 兼容包装。"""

import os
from pathlib import Path

import pytest

from pyefun.模块 import 通用实用函数 as 工具
from pyefun.模块.缓存工具 import 缓存, 缓存标记
from pyefun.模块.进度显示 import 进度显示


def test_字典():
    数据 = {"a": 3, "b": 1}
    assert 工具.字典_取最小值(数据) == "b"
    assert 工具.字典_分组("xyz", [1, 1, 2]) == {1: ["x", "y"], 2: ["z"]}
    assert 工具.字典_统计("aab") == {"a": 2, "b": 1}
    assert 工具.字典_取值(数据, ["b", "c"]) == [1, None]
    assert 工具.字典_取子集(数据, ["b"]) == {"b": 1}
    with pytest.raises(KeyError):
        工具.字典_取子集(数据, ["c"])
    assert 工具.字典_合并(数据, {"b": 2}) == {"a": 3, "b": 2}
    assert 工具.字典_差集(数据, {"b"}) == {"a": 3}
    assert 工具.字典_根据值重建(str, 数据) == {"a": "3", "b": "1"}
    assert 工具.字典_根据健重建(str.upper, 数据) == {"A": 3, "B": 1}
    assert list(工具.字典_根据值排序(数据)) == ["b", "a"]
    assert list(工具.字典_根据键排序(数据)) == ["a", "b"]
    assert 工具.字典_交换健值(数据) == {3: "a", 1: "b"}
    assert 工具.字典_查找重复项("aba") == {"a": [0, 2]}
    assert 工具.数组_合并为字典("ab", [3, 1]) == 数据
    for 类型 in (工具.灵活字典, 工具.灵活有序字典):
        字典 = 类型()
        字典[1][2] = 3
        assert 字典 == {1: {2: 3}}


def test_数组():
    assert 工具.数组_查找重复项("abcab") == {"a": [0, 3], "b": [1, 4]}
    assert list(工具.数组_索引取值("ab", [1, 0])) == ["b", "a"]
    assert list(工具.数组_逻辑取值("ab", [False, True])) == ["b"]
    assert list(工具.数组_转平面([[1], [2, 3]])) == [1, 2, 3]
    assert list(工具.数组_去重复("aAb", key=str.lower)) == ["a", "b"]
    assert list(工具.数组_取唯一值的索引("aab")) == [0, 2]
    assert 工具.数组_取唯一值的逻辑值("aab") == [True, False, True]
    assert 工具.数组_构建逻辑值列表([0, 2]) == [True, False, True]
    assert 工具.数组_是否全部相同([])
    assert 工具.数组_排序索引([20, 10]) == [1, 0]
    assert 工具.数组_取最小值([20, 10]) == 1
    assert 工具.数组_弹出([20, 10]) == 20
    assert list(工具.分块([1, 2, 3], 2)) == [[1, 2], [3]]


def test_路径(tmp_path):
    assert 工具.路径_名字处理("1.txt", 名称="2") == "2.txt"
    assert 工具.路径_合并("a", "b") == 工具.路径_拼接("a", "b") == os.path.join("a", "b")
    assert 工具.路径_分割dir_basename("a/b") == ("a", "b")
    assert 工具.路径_获取目录路径("a/b") == "a"
    assert 工具.路径_获取文件名("a/b") == "b"
    assert 工具.路径_优化路径("a\\b//c") == os.path.join("a", "b", "c")
    目录 = 工具.目录_创建(str(tmp_path / "子目录"))
    assert Path(目录).is_dir()
    assert list(工具.查找文件或目录("子目录", [str(tmp_path)])) == [目录]
    assert 工具.路径_展开路径("~") == 工具.路径_取用户目录()
    assert 工具.路径_替换为用户路径(工具.路径_取用户目录()) == "~"


def test_临时目录和终端():
    with 工具.临时目录() as 临时:
        路径 = 临时.取路径()
        assert Path(路径).exists()
    assert not Path(路径).exists()
    临时 = 工具.临时目录()
    路径 = 临时.初始化()
    assert Path(路径).exists()
    临时.清理()
    assert not Path(路径).exists()
    with 工具.控制台() as 输出:
        print("测试")
    assert 输出.获取内容() == "测试"
    assert 工具.命令行_是否存在参数("--test", argv=["--test"])
    assert 工具.命令行_获取参数("--name", argv=["--name", "a"]) == "a"


def test_缓存(tmp_path):
    对象 = 缓存(缓存目录=str(tmp_path), 信息级别=0)
    assert 对象.读入() is None
    对象.保存([1, "2"])
    assert 对象.是否存在()
    assert 对象.读入() == [1, "2"]
    assert Path(对象.取缓存文件路径()).name in 对象.取缓存文件列表()
    对象.清空()
    assert not 对象.是否存在()
    标记 = 缓存标记("进度", 缓存目录=str(tmp_path), 信息级别=0)
    assert 标记.检查标记()
    标记.保存标记()
    assert not 标记.检查标记()


def test_文本与进度():
    assert 工具.文本_代码块("\n    一\n    二\n") == "一\n二"
    assert 工具.文本_段落("a  b") == "a b"
    assert 工具.文本_缩进("a", ">") == ">a"
    assert 工具.文本_水平合并(["a", "b"]) == "ab"
    assert 工具.文本_转unicode(b"a") == "a"
    assert list(进度显示(range(3), 启用=False)) == [0, 1, 2]
    进度 = 进度显示(总数=2)
    进度.开始()
    进度.下一步()
    assert "1/2" in 进度.取进度()
    进度.完成()


def test_命令前台读取输出后台只启动一次(tmp_path, monkeypatch):
    import subprocess
    import sys

    assert 工具.运行命令([sys.executable, "-I", "-c", "print(123)"]).strip() == "123"
    子进程 = []
    启动 = subprocess.Popen

    def 记录启动(*args, **kwargs):
        进程 = 启动(*args, **kwargs)
        子进程.append(进程)
        return 进程

    monkeypatch.setattr(subprocess, "Popen", 记录启动)
    标记 = tmp_path / "done.txt"
    程序 = (
        "import sys\nsys.stdout.write('a' * 200000)\nwith open('done.txt', 'a') as f: f.write('ok')"
    )
    try:
        结果 = 工具.运行命令(
            [sys.executable, "-I", "-c", 程序], 运行目录=str(tmp_path), 后台运行=True
        )
        assert 结果 is None
        assert len(子进程) == 1
        assert 子进程[0].wait(timeout=10) == 0
        assert 标记.read_text() == "ok"
    finally:
        for 进程 in 子进程:
            if 进程.poll() is None:
                进程.kill()
            进程.communicate(timeout=10)
    with pytest.raises(FileNotFoundError):
        工具.运行命令([str(tmp_path / "不存在的程序")], 后台运行=True)


def test_缓存按键和旧版本参数分别隔离(tmp_path):
    def 创建(key):
        return 缓存(key=key, 缓存目录=str(tmp_path), 信息级别=0)

    对象 = 创建("甲")
    默认路径 = 对象.取缓存文件路径()
    对象.保存("原版")
    对象.保存(1, cfgstr="v1")
    对象.保存(2, "v2")
    assert 对象.取缓存文件路径() == 默认路径
    assert len({默认路径, 对象.取缓存文件路径("v1"), 对象.取缓存文件路径("v2")}) == 3
    assert 创建("甲").读入("v1") == 1
    assert 创建("乙").读入("v1") is None
    assert 对象.是否存在("v2")
    对象.清空(cfgstr="v1")
    assert not 对象.是否存在("v1")
    assert 对象.读入("v2") == 2 and 对象.读入() == "原版"


def test_缓存标记与同名数据各自保存(tmp_path):
    参数 = dict(缓存目录=str(tmp_path), 信息级别=0)
    数据 = 缓存(**参数)
    数据.保存("原数据")
    标记 = 缓存标记(**参数)
    assert 标记.检查标记() == "no_cert"
    标记.保存标记()
    assert 数据.读入() == "原数据"
    数据.清空()
    assert 缓存标记(**参数).检查标记() is False


def test_标记按版本跟踪产物并可跨实例检查(tmp_path):
    def 创建():
        return 缓存标记("编译", 缓存目录=str(tmp_path), 信息级别=0)

    甲, 乙 = tmp_path / "甲.txt", tmp_path / "乙.txt"
    甲.write_bytes(b"a")
    乙.write_bytes(b"b")
    标记 = 创建()
    标记.保存标记(cfgstr="v1", product=str(甲))
    标记.保存标记("v2", [str(甲), str(乙)])
    assert 创建().检查标记("v1") is False
    assert 创建().检查标记("v2") is False
    assert 标记.检查标记() == "no_cert"
    乙.unlink()
    assert 创建().检查标记("v2") == "missing_products"
    assert 标记.检查标记("v1") is False
    甲.write_bytes(b"longer")
    assert 创建().检查标记("v1")
    with pytest.raises(OSError):
        标记.保存标记(product=str(乙))
    禁用 = 缓存标记(缓存目录=str(tmp_path), 启用=False, 信息级别=0)
    assert 禁用.保存标记("v1", str(乙)) is None
    assert 禁用.检查标记("v1") == "disabled"
