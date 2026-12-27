"""列表、字典和数组的增删查改、排序与抽样。索引从 0 开始。"""

import random
from collections.abc import Callable, Iterable, Sequence
from operator import itemgetter as _取子项
from typing import Any, TypeVar

_T = TypeVar("_T")


class 数组:
    """对列表进行原地操作。构造时浅拷贝输入，取所有成员返回内部列表。"""

    def __init__(self, data: Iterable[Any] = ()) -> None:
        """从可迭代对象创建数组，省略时创建空数组。

        Args:
            data: 逐个读取初始成员。创建新的外层列表，嵌套对象仍与原数据共享。
        """
        self.val = list(data)

    def 加入成员(self, object: Any) -> None:
        """追加一个成员到末尾。

        Args:
            object: 要追加的单个值。传入列表时会把整个列表作为一个成员。
        """
        self.val.append(object)

    def 统计成员次数(self, object: Any) -> int:
        """返回给定成员出现的次数。

        Args:
            object: 与各成员逐一比较的值。没有相等的成员时计数为 0。
        """
        return self.val.count(object)

    def 查找成员(self, object: Any) -> int:
        """返回第一个匹配成员的索引。

        Args:
            object: 按相等关系查找的值，位置从 0 开始。

        Raises:
            ValueError: 数组中没有这个值。
        """
        return self.val.index(object)

    def 弹出成员(self, index: int = -1) -> Any:
        """删除并返回指定位置的成员。

        Args:
            index: 要移除的成员位置，从 0 开始，-1 表示最后一个。

        Raises:
            IndexError: 数组为空或位置超出范围。
        """
        return self.val.pop(index)

    def 插入成员(self, object: Any, index: int = -1) -> None:
        """在指定位置之前插入一个成员。

        Args:
            object: 插入的单个值。
            index: 从 0 开始的插入位置。用 -1 插在最后一个成员前，追加到末尾可用加入成员。

        Examples:
            from pyefun.基础 import 数组

            队列 = 数组(["甲", "丙"])
            队列.插入成员("乙", index=1)
            队列.加入成员("丁")
            首位 = 队列.弹出成员(0)
            assert 首位 == "甲"
            assert 队列.取所有成员() == ["乙", "丙", "丁"]
        """
        self.val.insert(index, object)

    def 移除成员(self, object: Any) -> None:
        """从数组中移除一个匹配成员。

        Args:
            object: 按值删除，重复出现时仅删除第一个。

        Raises:
            ValueError: 数组中没有这个值。
        """
        self.val.remove(object)

    def 翻转(self) -> None:
        """原地反转数组。"""
        self.val.reverse()

    def 排序(self, **kwargs: Any) -> None:
        """按 list.sort 的规则原地排序。

        Args:
            kwargs: 用 key 指定从每个成员提取比较值的函数，用 reverse=True 改为降序。
        """
        self.val.sort(**kwargs)

    def 从大到小(self, 下标: int = 0) -> None:
        """原地降序排列。元组及列表按指定下标的值比较。

        Args:
            下标: 列表或元组中用于比较的字段索引，从 0 开始。其他成员直接按自身比较。

        Raises:
            IndexError: 某个列表或元组没有指定字段。
        """
        self.排序(reverse=True, key=_排序键(self, 下标))

    def 从小到大(self, 下标: int = 0) -> None:
        """原地升序排列。元组及列表按指定下标的值比较。

        Args:
            下标: 列表或元组中用于比较的字段索引，从 0 开始。其他成员直接按自身比较。

        Raises:
            IndexError: 某个列表或元组没有指定字段。
        """
        self.排序(key=_排序键(self, 下标))

    def 取所有成员(self) -> list[Any]:
        """返回内部列表，调用者可直接修改。"""
        return self.val

    def 清空(self) -> None:
        """将内部列表替换为空列表，之前返回的列表保持不变。"""
        self.val = []


_子序列 = (tuple, list)


def _成员同类(成员: list[Any], 类型: type) -> bool:
    # 调用者可通过取所有成员随时修改列表，不能缓存类型或只判断首项。
    for 项 in 成员:
        if type(项) is not 类型:
            return False
    return True


def _排序键(对象: 数组, 下标: int) -> Callable[[Any], Any] | None:
    """同类内置成员交给列表直接排序或按列取值，混排和子类仍逐项判断。"""
    if type(对象) is 数组 and type(对象.val) is list and 对象.val:
        类型 = type(对象.val[0])
        if 类型 is int or 类型 is str or 类型 is float or 类型 is bytes:
            if _成员同类(对象.val, 类型):
                return None
        elif (类型 is tuple or 类型 is list) and type(下标) is int:
            if _成员同类(对象.val, 类型):
                return _取子项(下标)
    return lambda 项: 项[下标] if isinstance(项, _子序列) else 项


def 字典_取值并删除(字典: dict, 键: Any, 失败返回值: Any = None) -> Any:
    """删除指定键并返回原值，键不存在时返回失败返回值。

    Args:
        字典: 会移除命中项的原字典。
        键: 要查找并删除的键。
        失败返回值: 键缺失时的返回值，此时字典保持不变。
    """
    return 字典.pop(键, 失败返回值)


def 字典_取指定键值(字典: dict, 键: Any, 失败返回值: Any = None) -> Any:
    """读取指定键对应的值，键不存在时返回失败返回值。

    Args:
        字典: 只读取内容，缺少键时不会新增条目。
        键: 要查找的键。
        失败返回值: 仅在键缺失时使用，已有值为 None 时仍返回 None。
    """
    return 字典.get(键, 失败返回值)


def 字典_清空(字典: dict) -> bool:
    """原地清空字典并返回 True。

    Args:
        字典: 要删除全部键值对的字典，其他引用也能看到修改。
    """
    字典.clear()
    return True


def 字典_拷贝(新字典: dict, 原字典: dict) -> bool:
    """用原字典的浅拷贝替换新字典的全部内容并返回 True。

    Args:
        新字典: 接收结果的字典。原有条目将被清空。
        原字典: 提供键值对的字典。嵌套对象仍然共享，两个参数是同一对象时保持原样。
    """
    if 新字典 is not 原字典:
        新字典.clear()
        新字典.update(原字典)
    return True


def 字典_生成(键值列表: Iterable, 键值: Any) -> dict:
    """按键创建字典，所有键共享同一个初始值对象。

    Args:
        键值列表: 提供键的可迭代对象，重复键只保留一份。
        键值: 每个键对应的初始值。若传入列表，通过任一键修改该列表都会影响其他键。
    """
    return dict.fromkeys(键值列表, 键值)


def 字典_转列表(字典: dict) -> list[tuple[Any, Any]]:
    """按插入顺序返回 (键, 值) 二元组列表。

    Args:
        字典: 要展开的字典。原字典保留，值对象不会被复制。
    """
    return list(字典.items())


def 字典_取全部键(字典: dict) -> list:
    """按插入顺序返回所有键。

    Args:
        字典: 要读取的字典，空字典得到空列表。
    """
    return list(字典)


def 字典_取全部值(字典: dict) -> list:
    """按插入顺序返回所有值。

    Args:
        字典: 要读取的字典。不同键对应的相同值也会重复保留。
    """
    return list(字典.values())


def 字典_取出并删除最后键值(字典: dict) -> tuple[Any, Any]:
    """移除并返回最后插入的键值对。

    Args:
        字典: 要弹出末项的字典。更新已有键的值不会改变它的插入顺序。

    Raises:
        KeyError: 字典为空。
    """
    return 字典.popitem()


def 字典_取值添加(字典: dict, 键: Any, 值: Any = None) -> Any:
    """返回已有键的值，键不存在时写入并返回指定值。

    Args:
        字典: 用于查找和补充条目的原字典。
        键: 要读取或新增的键。
        值: 仅在键不存在时写入，不覆盖已有值。

    Examples:
        from pyefun.基础 import 字典_取值添加

        分组 = {}
        for 分类, 商品 in [("水果", "苹果"), ("水果", "梨")]:
            字典_取值添加(分组, 分类, []).append(商品)
        assert 分组 == {"水果": ["苹果", "梨"]}
    """
    return 字典.setdefault(键, 值)


def 列表_转字典(列表: Iterable[Sequence]) -> dict:
    """取每项的前两个成员作为键和值，重复键保留最后一个值。

    Args:
        列表: 每项至少含两个成员，第一个作为键，第二个作为值，其余忽略。

    Raises:
        IndexError: 某项不足两个成员。
        TypeError: 某项的首个成员不能作为字典键。
    """
    return {x[0]: x[1] for x in 列表}


def 列表_合并为字典(列表1: Iterable, 列表2: Iterable) -> dict:
    """将键和值按位置配对，以较短的序列为准。

    Args:
        列表1: 依次提供键。重复键会采用最后一次配对的值。
        列表2: 依次提供对应值，多出的键或值都会忽略。
    """
    return dict(zip(列表1, 列表2))


def 列表_加入成员(列表: list, 值: Any) -> bool:
    """在列表末尾追加成员并返回 True。

    Args:
        列表: 会被直接修改的目标列表。
        值: 追加为单个成员。要逐项追加多个值，请用列表_合并列表。
    """
    列表.append(值)
    return True


def 列表_插入成员(列表: list, 位置: int, 值: Any) -> bool:
    """在指定位置之前插入成员并返回 True。

    Args:
        列表: 会被直接修改的目标列表。
        位置: 从 0 开始，-1 表示末项之前，超过长度时追加到末尾。
        值: 插入的单个成员。
    """
    列表.insert(位置, 值)
    return True


def 列表_取出现次数(列表: list, 值: Any) -> int:
    """返回指定值在列表中出现的次数。

    Args:
        列表: 要遍历的列表，统计后保持不变。
        值: 与成员比较的值。没有相等的成员时返回 0。
    """
    return 列表.count(值)


def 列表_合并列表(列表: list, 新列表: Iterable) -> bool:
    """将新列表的各成员追加到列表末尾并返回 True。

    Args:
        列表: 接收新成员的列表，会在原列表上追加。
        新列表: 按迭代顺序逐个追加的成员。传入字符串时会逐字追加。
    """
    列表.extend(新列表)
    return True


def 列表_查找成员位置(列表: list, 值: Any) -> int:
    """返回首次匹配的索引，从 0 开始。

    Args:
        列表: 从左到右查找的列表。
        值: 按相等关系匹配的值。

    Raises:
        ValueError: 列表中没有这个值。
    """
    return 列表.index(值)


def 列表_取值并删除(列表: list[_T], 位置: int | None = None) -> _T:
    """删除并返回指定位置的成员。

    Args:
        列表: 会被移除一个成员的列表。
        位置: 要取出的索引，从 0 开始。None 或 -1 均表示最后一个。

    Raises:
        IndexError: 列表为空或位置超出范围。
    """
    return 列表.pop(-1 if 位置 is None else 位置)


def 列表_删除指定值(列表: list, 值: Any) -> bool:
    """删除第一个匹配的成员并返回 True。

    Args:
        列表: 会被直接修改的列表。
        值: 按值匹配。即使有多项相等，也只移除第一项。

    Raises:
        ValueError: 列表中没有这个值。
    """
    列表.remove(值)
    return True


def 列表_倒序排列(列表: list) -> bool:
    """原地反转列表并返回 True。

    Args:
        列表: 要逆序的列表。仅颠倒当前顺序，不比较成员大小。
    """
    列表.reverse()
    return True


def 列表_大小排序(列表: list, 排序方式: bool = False) -> bool:
    """按成员大小原地排序并返回 True。

    Args:
        列表: 会被直接修改的列表。成员之间需能比较大小。
        排序方式: False 为升序，True 为降序。
    """
    列表.sort(reverse=排序方式)
    return True


def 数组_按成员长度排序(数组: Iterable[Any]) -> list:
    """按成员长度从长到短返回新列表。

    Args:
        数组: 成员需支持 len，例如字符串或列表。等长成员保留原顺序。
    """
    return sorted(数组, key=len, reverse=True)


def 数组_按子成员大小排序(数组: Iterable[Sequence], 成员索引: int) -> list:
    """按指定列升序返回新列表。

    Args:
        数组: 由多行数据组成，每行可以是列表或元组。
        成员索引: 每行用于比较的列索引，从 0 开始，-1 表示最后一列。

    Raises:
        IndexError: 某一行没有指定的列。

    Examples:
        from pyefun.基础 import 数组_按子成员大小排序

        成绩 = [("甲", 90), ("乙", 80)]
        assert 数组_按子成员大小排序(成绩, 1) == [("乙", 80), ("甲", 90)]
        assert 成绩[0] == ("甲", 90)
    """
    return sorted(数组, key=_取子项(成员索引))


def 数组_取随机成员数组(数组: Sequence[_T], 数量: int) -> list[_T]:
    """不重复抽取同一位置，原序列保持不变。

    Args:
        数组: 供抽样的序列。不同位置的值即使相同，也能分别被选中。
        数量: 要抽取的成员数，填 0 得到空列表。

    Raises:
        ValueError: 抽取数量小于 0 或超过序列长度。
    """
    return random.sample(数组, 数量)


def 数组_取随机成员(数组: Sequence[_T]) -> _T:
    """随机返回一个成员。

    Args:
        数组: 供选择的非空序列，选中后不会删除该成员。

    Raises:
        IndexError: 序列为空。
    """
    return random.choice(数组)
