"""阿里云适配器。安装 pyefun[cloud] 后，按需从 fc 或 oss 子包导入中文接口。"""

from importlib import import_module
from types import ModuleType

__all__: list[str] = []


def _加载SDK(模块名: str) -> ModuleType:
    """目标 SDK 未安装时给出安装提示，保留其内部依赖报错。"""
    try:
        return import_module(模块名)
    except ModuleNotFoundError as exc:
        if exc.name != 模块名:
            raise
        包名 = "aliyun-fc2" if 模块名 == "fc2" else 模块名
        raise ModuleNotFoundError(f"缺少 {包名}，请安装 pyefun[cloud]", name=模块名) from exc
