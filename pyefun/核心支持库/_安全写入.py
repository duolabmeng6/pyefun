"""普通文件先写入同一文件系统的独立目录，完整关闭后再新建或替换。"""

import os
import shutil
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


def _文件路径(名称: str) -> Path:
    # Path 会消去末尾的斜杠和单点，先拒绝“报告.txt/.”这类目录路径。
    if os.path.basename(名称) in ("", ".", ".."):
        raise IsADirectoryError(名称)
    return Path(名称)


@contextmanager
def _安全覆盖(文件名: str | os.PathLike[str], *, 仅普通文件: bool = False) -> Iterator[Path]:
    """默认跟随符号链接，保留文件后缀与普通权限位。写入者必须在退出上下文前关闭文件。"""
    文件 = _文件路径(os.fsdecode(文件名)).absolute()
    try:
        原件 = 文件.stat(follow_symlinks=not 仅普通文件)
    except FileNotFoundError:
        原件 = None

    # stat 已拒绝循环链接。允许末级文件尚未创建，但不能把“缺失目录/../原件”简化成“原件”。
    目标 = 文件
    while not 仅普通文件 and 目标.is_symlink():
        目标 = 目标.parent / _文件路径(os.readlink(目标))
    if ".." in 目标.parts:
        目标 = 目标.parent.resolve(strict=True) / 目标.name

    if 原件 is not None:
        if stat.S_ISDIR(原件.st_mode):
            raise IsADirectoryError(文件)
        if 仅普通文件 and (
            not stat.S_ISREG(原件.st_mode)
            or getattr(原件, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise PermissionError(f"只能覆盖普通文件 {文件}")
        if not stat.S_ISREG(原件.st_mode):
            # 设备和管道必须直接写入，不能替换其目录项。
            yield 目标
            return
        if not os.access(目标, os.W_OK):
            raise PermissionError(文件)

    with TemporaryDirectory(dir=目标.parent, prefix=".pyefun-") as 目录:
        暂存 = Path(目录) / 文件.name
        yield 暂存
        if 原件 is not None:
            暂存.chmod(原件.st_mode & 0o777)
        os.replace(暂存, 目标)


def _另存新文件(临时: Path, 目标: Path) -> None:
    """只创建尚不存在的目录项。同一文件系统优先用硬链接，避免再复制整段视频。"""
    try:
        目标.hardlink_to(临时)
        return
    except FileExistsError:
        raise
    except OSError:
        # FAT 等文件系统不支持硬链接，独占创建仍能保护同名文件。
        pass
    with 临时.open("rb") as 源:
        输出 = 目标.open("xb")
        try:
            with 输出:
                shutil.copyfileobj(源, 输出)
        except BaseException:
            目标.unlink(missing_ok=True)
            raise


@contextmanager
def _安全新建(目标: Path) -> Iterator[Path]:
    """在做耗时或收费的工作前先检查目标。提交时再次确保不覆盖已有文件。"""
    if 目标.exists() or 目标.is_symlink():
        raise FileExistsError(f"目标已存在 {目标}")
    with TemporaryDirectory(dir=目标.parent, prefix=".pyefun-") as 目录:
        临时 = Path(目录) / ("output" + 目标.suffix)
        yield 临时
        _另存新文件(临时, 目标)
