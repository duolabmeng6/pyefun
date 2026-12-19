"""列表、字典和数组的增删查改、排序与抽样。索引从 0 开始。"""

import random
from collections.abc import Callable, Iterable, Sequence
from operator import itemgetter as _取子项
from typing import Any, TypeVar

_T = TypeVar("_T")


class 数组:
    """对列表进行原地操作。构造时浅拷贝输入，取所有成员返回内部列表。"""

    def __init__(self, data: Iterable[Any] = ()) -> None:
        """从可迭代对象创建数组，省略时创建空数组。"""
        self.val = list(data)

    def 加入成员(self, object: Any) -> None:
        """追加一个成员到末尾。"""
        self.val.append(object)

    def 统计成员次数(self, object: Any) -> int:
        """返回给定成员出现的次数。"""
        return self.val.count(object)

    def 查找成员(self, object: Any) -> int:
        """返回第一个匹配成员的索引，未找到时引发 ValueError。"""
        return self.val.index(object)

    def 弹出成员(self, index: int = -1) -> Any:
        """删除并返回指定成员，默认取末尾。索引越界引发 IndexError。"""
        return self.val.pop(index)

    def 插入成员(self, object: Any, index: int = -1) -> None:
        """在指定位置之前插入。默认 -1 表示末尾成员之前。"""
        self.val.insert(index, object)

    def 移除成员(self, object: Any) -> None:
        """删除第一个匹配成员，未找到时引发 ValueError。"""
        self.val.remove(object)

    def 翻转(self) -> None:
        """原地反转数组。"""
        self.val.reverse()

    def 排序(self, **kwargs: Any) -> None:
        """原地排序，接受 list.sort 的 key 和 reverse 关键字参数。"""
        self.val.sort(**kwargs)

    def 从大到小(self, 下标: int = 0) -> None:
        """原地降序排列。元组及列表按指定下标的值比较。"""
        self.排序(reverse=True, key=_排序键(下标))

    def 从小到大(self, 下标: int = 0) -> None:
        """原地升序排列。元组及列表按指定下标的值比较。"""
        self.排序(key=_排序键(下标))

    def 取所有成员(self) -> list[Any]:
        """返回内部列表，调用者可直接修改。"""
        return self.val

    def 清空(self) -> None:
        """将内部列表替换为空列表，之前返回的列表保持不变。"""
        self.val = []


def _排序键(下标: int) -> Callable[[Any], Any]:
    """只对元组和列表取子成员，字符串等直接比较。"""
    子序列 = (tuple, list)
    return lambda 项: 项[下标] if isinstance(项, 子序列) else 项


def 字典_取值并删除(字典: dict, 键: Any, 失败返回值: Any = None) -> Any:
    """删除指定键并返回原值，键不存在时返回失败返回值。"""
    return 字典.pop(键, 失败返回值)


def 字典_取指定键值(字典: dict, 键: Any, 失败返回值: Any = None) -> Any:
    """读取指定键对应的值，键不存在时返回失败返回值。"""
    return 字典.get(键, 失败返回值)


def 字典_清空(字典: dict) -> bool:
    """原地清空字典并返回 True。"""
    字典.clear()
    return True


def 字典_拷贝(新字典: dict, 原字典: dict) -> bool:
    """用原字典的浅拷贝替换新字典的全部内容并返回 True。"""
    if 新字典 is not 原字典:
        新字典.clear()
        新字典.update(原字典)
    return True


def 字典_生成(键值列表: Iterable, 键值: Any) -> dict:
    """按键创建字典，所有键共享同一个初始值对象。"""
    return dict.fromkeys(键值列表, 键值)


def 字典_转列表(字典: dict) -> list[tuple[Any, Any]]:
    """按插入顺序返回 (键, 值) 二元组列表。"""
    return list(字典.items())


def 字典_取全部键(字典: dict) -> list:
    """按插入顺序返回所有键。"""
    return list(字典)


def 字典_取全部值(字典: dict) -> list:
    """按插入顺序返回所有值。"""
    return list(字典.values())


def 字典_取出并删除最后键值(字典: dict) -> tuple[Any, Any]:
    """移除并返回最后插入的键值对。空字典引发 KeyError。"""
    return 字典.popitem()


def 字典_取值添加(字典: dict, 键: Any, 值: Any = None) -> Any:
    """返回已有键的值，键不存在时写入并返回指定值。"""
    return 字典.setdefault(键, 值)


def 列表_转字典(列表: Iterable[Sequence]) -> dict:
    """取每项的前两个成员作为键和值，重复键保留最后一个值。"""
    return {x[0]: x[1] for x in 列表}


def 列表_合并为字典(列表1: Iterable, 列表2: Iterable) -> dict:
    """将键和值按位置配对，以较短的序列为准。"""
    return dict(zip(列表1, 列表2))


def 列表_加入成员(列表: list, 值: Any) -> bool:
    """在列表末尾追加成员并返回 True。"""
    列表.append(值)
    return True


def 列表_插入成员(列表: list, 位置: int, 值: Any) -> bool:
    """在指定位置之前插入成员并返回 True。"""
    列表.insert(位置, 值)
    return True


def 列表_取出现次数(列表: list, 值: Any) -> int:
    """返回指定值在列表中出现的次数。"""
    return 列表.count(值)


def 列表_合并列表(列表: list, 新列表: Iterable) -> bool:
    """将新列表的各成员追加到列表末尾并返回 True。"""
    列表.extend(新列表)
    return True


def 列表_查找成员位置(列表: list, 值: Any) -> int:
    """返回首次匹配的索引，未找到时引发 ValueError。"""
    return 列表.index(值)


def 列表_取值并删除(列表: list[_T], 位置: int | None = None) -> _T:
    """删除并返回指定成员，默认取末尾。索引越界引发 IndexError。"""
    return 列表.pop(-1 if 位置 is None else 位置)


def 列表_删除指定值(列表: list, 值: Any) -> bool:
    """删除第一个匹配的成员并返回 True，未找到时引发 ValueError。"""
    列表.remove(值)
    return True


def 列表_倒序排列(列表: list) -> bool:
    """原地反转列表并返回 True。"""
    列表.reverse()
    return True


def 列表_大小排序(列表: list, 排序方式: bool = False) -> bool:
    """原地排序并返回 True。默认升序，排序方式为 True 时降序。"""
    列表.sort(reverse=排序方式)
    return True


def 数组_按成员长度排序(数组: Iterable[Any]) -> list:
    """按成员长度从长到短返回新列表。"""
    return sorted(数组, key=len, reverse=True)


def 数组_按子成员大小排序(数组: Iterable[Sequence], 成员索引: int) -> list:
    """按指定子成员升序返回新列表，索引越界引发 IndexError。"""
    return sorted(数组, key=_取子项(成员索引))


def 数组_取随机成员数组(数组: Sequence[_T], 数量: int) -> list[_T]:
    """按位置无放回抽样。数量为负或超过成员数时引发 ValueError。"""
    return random.sample(数组, 数量)


def 数组_取随机成员(数组: Sequence[_T]) -> _T:
    """随机返回一个成员，空序列引发 IndexError。"""
    return random.choice(数组)
