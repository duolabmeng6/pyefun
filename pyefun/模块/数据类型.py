"""兼容旧代码的中文数据类型名。"""

from collections import OrderedDict


class 有序字典(OrderedDict):
    """保留插入顺序，支持 move_to_end 等 OrderedDict 操作。

    Examples:
        from pyefun.模块.数据类型 import 有序字典

        任务 = 有序字典([("校对", 1), ("排版", 2)])
        任务.move_to_end("校对")
        assert list(任务) == ["排版", "校对"]
    """
