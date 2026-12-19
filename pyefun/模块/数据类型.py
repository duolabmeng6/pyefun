"""兼容旧代码的中文数据类型名。"""

from collections import OrderedDict


class 有序字典(OrderedDict):
    """保留插入顺序，支持 move_to_end 等 OrderedDict 操作。"""
