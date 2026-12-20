"""普通文件先写入同一文件系统的独立目录，完整关闭后再替换。"""

import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def _安全覆盖(文件名: str | os.PathLike[str]) -> Iterator[Path]:
    """保留符号链接、文件后缀与普通权限位。写入者必须在退出上下文前关闭文件。"""
    名称 = os.fsdecode(文件名)
    if not os.path.basename(名称):
        raise IsADirectoryError(名称)
    文件 = Path(名称).absolute()
    目标 = 文件.resolve() if 文件.is_symlink() else 文件
    try:
        原件 = 目标.stat()
    except FileNotFoundError:
        原件 = None

    if 原件 is not None:
        if stat.S_ISDIR(原件.st_mode):
            raise IsADirectoryError(名称)
        if not stat.S_ISREG(原件.st_mode):
            # 设备和管道必须直接写入，不能替换其目录项。
            yield 目标
            return
        if not os.access(目标, os.W_OK):
            raise PermissionError(名称)

    with TemporaryDirectory(dir=目标.parent, prefix=".pyefun-") as 目录:
        暂存 = Path(目录) / 文件.name
        yield 暂存
        if 原件 is not None:
            暂存.chmod(原件.st_mode & 0o777)
        os.replace(暂存, 目标)
