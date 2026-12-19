"""验证列表、字典和数组的原地操作及边界。"""

import pytest

from pyefun.核心支持库 import 数组操作 as 集合


def test_数组成员操作():
    原数据 = [1, 2]
    a = 集合.数组(原数据)
    a.加入成员(2)
    a.插入成员(0, index=1)
    assert a.取所有成员() == [1, 0, 2, 2]
    assert a.查找成员(2) == 2
    assert a.统计成员次数(2) == 2
    assert a.弹出成员() == 2
    a.移除成员(0)
    a.翻转()
    assert a.取所有成员() == [2, 1]
    assert 原数据 == [1, 2]
    a.清空()
    assert a.取所有成员() == []
    with pytest.raises(IndexError):
        a.弹出成员()
    with pytest.raises(ValueError):
        a.查找成员(1)


def test_数组排序():
    a = 集合.数组([1, 42, 21])
    a.从大到小()
    assert a.取所有成员() == [42, 21, 1]
    a.从小到大()
    assert a.取所有成员() == [1, 21, 42]
    a.排序(key=lambda x: x % 10, reverse=True)
    assert a.取所有成员() == [42, 1, 21]
    b = 集合.数组([("b", 1), ["a", 2]])
    b.从大到小(1)
    assert b.取所有成员() == [["a", 2], ("b", 1)]
    b.从小到大(1)
    assert b.取所有成员() == [("b", 1), ["a", 2]]


def test_字典操作():
    共用值 = []
    原字典 = 集合.字典_生成("甲乙", 共用值)
    新字典 = {"旧键": 1}
    assert 集合.字典_拷贝(新字典, 原字典)
    assert 新字典 == 原字典 == {"甲": [], "乙": []}
    assert 新字典["甲"] is 原字典["乙"] is 共用值
    assert 集合.字典_拷贝(新字典, 新字典)
    assert 集合.字典_取全部键(新字典) == ["甲", "乙"]
    assert 集合.字典_取全部值(新字典) == [[], []]
    assert 集合.字典_取指定键值(新字典, "无", 0) == 0
    assert 集合.字典_取值添加(新字典, "乙", 3) is 共用值
    assert 集合.字典_取值添加(新字典, "丙", 3) == 3
    assert 集合.字典_取出并删除最后键值(新字典) == ("丙", 3)
    assert 集合.字典_取值并删除(新字典, "甲") is 共用值
    assert 集合.字典_取值并删除(新字典, "甲", "空") == "空"
    assert 集合.字典_转列表(新字典) == [("乙", [])]
    assert 集合.字典_清空(新字典) and not 新字典
    with pytest.raises(KeyError):
        集合.字典_取出并删除最后键值(新字典)


def test_列表操作():
    assert 集合.列表_转字典([("甲", 1), ("甲", 2)]) == {"甲": 2}
    assert 集合.列表_合并为字典("甲乙丙", [1, 2]) == {"甲": 1, "乙": 2}
    a = []
    assert 集合.列表_加入成员(a, 2)
    assert 集合.列表_插入成员(a, 0, 1)
    assert 集合.列表_合并列表(a, [2, 3])
    assert a == [1, 2, 2, 3]
    assert 集合.列表_取出现次数(a, 2) == 2
    assert 集合.列表_查找成员位置(a, 2) == 1
    assert 集合.列表_倒序排列(a) and a == [3, 2, 2, 1]
    assert 集合.列表_大小排序(a) and a == [1, 2, 2, 3]
    assert 集合.列表_删除指定值(a, 2) and a == [1, 2, 3]
    assert 集合.列表_取值并删除(a, 0) == 1
    assert 集合.列表_取值并删除(a) == 3
    assert a == [2]
    with pytest.raises(ValueError):
        集合.列表_查找成员位置(a, 3)


def test_数组排序与抽样():
    assert 集合.数组_按成员长度排序(["你", "程序", "🚀"]) == ["程序", "你", "🚀"]
    assert 集合.数组_按子成员大小排序(["ab", "ba"], 1) == ["ba", "ab"]
    assert sorted(集合.数组_取随机成员数组(range(4), 4)) == [0, 1, 2, 3]
    assert 集合.数组_取随机成员([3]) == 3
    with pytest.raises(ValueError):
        集合.数组_取随机成员数组([], 1)
    with pytest.raises(IndexError):
        集合.数组_取随机成员([])
