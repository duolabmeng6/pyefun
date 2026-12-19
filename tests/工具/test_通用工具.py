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
