"""安装 pyefun[devtools] 后可用 icecream 输出表达式和结果。"""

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
