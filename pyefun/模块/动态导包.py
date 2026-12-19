"""导入与 glob 表达式匹配的本地 Python 模块。"""

import glob
from importlib import import_module
from pathlib import Path


def 导入模块(pathname: str) -> dict[str, object]:
    """导入相对于模块搜索目录的可信 .py 文件，返回非双下划线名称。

    导入会执行模块顶层代码。按文件名排序，重名时后导入的对象优先。

    Args:
        pathname: 当前目录下可导入的模块路径模式，例如 `工具包/*.py`。

    Returns:
        名称到对象的字典。没有匹配的 Python 文件时返回空字典。

    Raises:
        ImportError: 文件对应的模块或其依赖无法导入。
    """
    结果 = {}
    for 路径 in sorted(glob.glob(pathname)):
        文件 = Path(路径)
        if 文件.suffix != ".py" or not 文件.is_file():
            continue
        模块 = import_module(".".join(文件.with_suffix("").parts))
        结果.update({名称: getattr(模块, 名称) for 名称 in dir(模块) if not 名称.startswith("__")})
    return 结果
