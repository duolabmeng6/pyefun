"""使用 `from pyefun.调试 import ic` 导入调试函数。

安装 `pyefun[devtools]` 后，`ic(值)` 会输出表达式和结果。请勿传入凭据或私人数据。
没有安装 icecream 时，兼容函数不输出内容。无参数时返回 `None`，单个参数原样返回，多项返回元组。"""

from typing import Any

try:
    from icecream import ic
except ModuleNotFoundError as error:
    if error.name != "icecream":
        raise

    def ic(*args: Any) -> Any:
        """未安装 icecream 时只返回参数，无参数时返回 None。"""
        if len(args) <= 1:
            return args[0] if args else None
        return args


__all__ = ["ic"]
