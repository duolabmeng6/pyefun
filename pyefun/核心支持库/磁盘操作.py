"""文件、目录和路径工具。

写入、复制和删除等布尔接口在失败时返回 False，可用
`设置_异常处理_显示信息` 控制异常提示。查询和权限操作按各函数说明抛出操作系统异常。
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from ._安全写入 import _安全覆盖
from .公用函数 import 异常处理返回类型逻辑型

# 旧入口按名称排序。编辑器只能从静态清单推断星号导入的类型。
if TYPE_CHECKING:
    import pyefun.文件 as _文件

    __all__ = []
    __all__.extend(_文件.__all__)
else:
    from ..文件 import _磁盘接口

    __all__ = sorted(_磁盘接口)

_路径 = str | os.PathLike[str]
_文件内容 = bytes | bytearray | memoryview | str | dict | list


def 取资源文件路径(relative_path: _路径 = "") -> str:
    """拼接资源路径。PyInstaller 使用解包目录，普通程序使用当前工作目录。

    Args:
        relative_path: 从资源根目录到目标文件的相对路径，例如 `images/logo.png`。
    """
    基准目录 = getattr(sys, "_MEIPASS", None) or os.getcwd()
    return os.path.join(基准目录, relative_path)


def 取运行目录() -> str:
    """打包后返回入口程序所在目录，否则返回 sys.path[0]（交互环境可为空字符串）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.realpath(sys.argv[0]))
    return sys.path[0]


def 取当前目录() -> str:
    """返回当前进程工作目录的绝对路径。"""
    return os.getcwd()


@异常处理返回类型逻辑型
def 复制文件(被复制的文件名: _路径, 复制到的文件名: _路径) -> bool:
    """复制文件内容，覆盖已有目标文件。父目录不存在或复制失败时返回 False。

    复制完成后才替换普通文件。源和目标指向同一文件时返回 False。

    Args:
        被复制的文件名: 已有的源文件路径。
        复制到的文件名: 目标路径须包含文件名。请先创建目标所在目录。
    """
    if os.path.exists(复制到的文件名) and os.path.samefile(被复制的文件名, 复制到的文件名):
        return False
    with _安全覆盖(复制到的文件名) as 暂存:
        shutil.copyfile(被复制的文件名, 暂存)
    return True


@异常处理返回类型逻辑型
def 复制目录(被复制的目录: _路径, 复制到的目录: _路径) -> bool:
    """递归复制目录。目标已存在、位于源目录内或复制失败时返回 False。

    Args:
        被复制的目录: 要整体复制的目录，包含其子目录和文件。
        复制到的目录: 尚不存在的目标目录路径，须位于源目录之外。
    """
    if Path(复制到的目录).resolve().is_relative_to(Path(被复制的目录).resolve()):
        return False
    shutil.copytree(被复制的目录, 复制到的目录)
    return True


@异常处理返回类型逻辑型
def 移动文件(被移动的文件: _路径, 移动到的位置: _路径) -> bool:
    """移动文件或目录。目标为已有目录时移入其中，失败返回 False。

    Args:
        被移动的文件: 要移动的文件或目录路径。
        移动到的位置: 可传新的完整路径，或传入已有目录以保留原名称。
    """
    shutil.move(被移动的文件, 移动到的位置)
    return True


def 文件_目录文件列表(路径: _路径 = ".") -> list[str]:
    """返回目录下的文件和子目录名称，不含路径。目录无法读取时抛出 OSError。

    Args:
        路径: 要查看的目录。仅列出当前层的条目，顺序由文件系统决定。
    """
    return os.listdir(路径)


def _遍历目录(路径: _路径) -> Iterator[tuple[str, list[str], list[str]]]:
    """沿用 os.walk 的顺序和错误处理。3.11 的递归实现每次只取第一层。"""
    if sys.version_info >= (3, 12):
        yield from os.walk(路径)
        return
    起点 = os.fspath(路径)
    待查 = [起点]
    while 待查:
        当前 = 待查.pop()
        if 当前 != 起点 and os.path.islink(当前):
            continue
        本层 = next(os.walk(当前), None)
        if 本层 is not None:
            yield 本层
            for 名 in reversed(本层[1]):
                待查.append(os.path.join(当前, 名))


def 文件_遍历子目录(路径: _路径 = ".") -> list[tuple[str, list[str], list[str]]]:
    """按 os.walk 返回目录路径、子目录名列表和文件名列表，跳过不可读目录。

    Args:
        路径: 遍历起点，结果包含此目录本身。

    Returns:
        每项是 `(目录路径, 子目录名列表, 文件名列表)`，其中名称不带上级路径。
    """
    return list(_遍历目录(路径))


def 文件_递归获取所有文件(路径: _路径 = ".") -> list[str]:
    """递归取得普通文件路径，保留输入的相对或绝对形式，不进入目录符号链接。

    Args:
        路径: 搜索起点。传入绝对路径时，结果也使用绝对路径。
    """
    return 文件_枚举(路径, name="")


@异常处理返回类型逻辑型
def 创建目录(路径: _路径, 自动创建目录: bool = True) -> bool:
    """按操作系统默认权限创建目录，遵守进程的 umask。

    Args:
        路径: 目标目录。
        自动创建目录: 为 True 时创建所有缺失的父目录。

    Returns:
        目录已存在或成功创建时返回 True。路径被文件占用或创建失败时返回 False。
    """
    if 自动创建目录:
        os.makedirs(路径, exist_ok=True)
    elif not os.path.isdir(路径):
        os.mkdir(路径)
    return True


def _编码文件内容(内容: _文件内容) -> bytes:
    """提前完成转换，避免因类型或编码错误截断原文件。"""
    if isinstance(内容, (dict, list)):
        内容 = json.dumps(内容)
    if isinstance(内容, str):
        return 内容.encode("utf-8")
    if isinstance(内容, (bytes, bytearray, memoryview)):
        return bytes(内容)
    raise TypeError("文件内容必须是字节数据、文本、字典或列表")


@异常处理返回类型逻辑型
def 写到文件(文件名: _路径, 欲写入文件的数据: _文件内容) -> bool:
    """覆盖写入文件，要求父目录已存在。

    普通文件写完并关闭后才替换，失败保留原内容。需要在目标目录创建临时文件。
    顺着符号链接写入。多个硬链接指向同一文件时，只有本次指定的路径获得新内容。

    Args:
        文件名: 目标路径。
        欲写入文件的数据: 字节数据原样写入，文本使用 UTF-8，字典和列表转换为 JSON。

    Returns:
        写入成功返回 True。数据无法序列化或写入失败时返回 False。
    """
    数据 = _编码文件内容(欲写入文件的数据)
    with _安全覆盖(文件名) as 暂存:
        暂存.write_bytes(数据)
    return True


def 读入文件(文件名: _路径) -> bytes:
    """以二进制方式读取整个文件。

    Args:
        文件名: 要完整读入内存的文件路径。

    Returns:
        原始字节。空文件和缺失文件都得到 `b""`，如需区分可先调用 `文件是否存在`。

    Raises:
        OSError: 打开文件被拒绝或读取过程中发生错误。
    """
    try:
        with open(os.fspath(文件名), "rb") as 文件:
            return 文件.read()
    except (FileNotFoundError, NotADirectoryError):
        return b""


@异常处理返回类型逻辑型
def 删除文件(路径: _路径) -> bool:
    """删除单个文件或符号链接。路径不存在、是目录或无权限时返回 False。

    Args:
        路径: 要移除的文件或链接路径。删除符号链接会保留它指向的文件。
    """
    os.remove(路径)
    return True


@异常处理返回类型逻辑型
def 删除目录(路径: _路径, 递归删除: bool = False) -> bool:
    """默认只删除空目录。开启递归时会永久删除目录及其内容。

    Args:
        路径: 要删除的目录。
        递归删除: 是否删除整个目录树，默认为 False。

    Returns:
        成功返回 True。失败、递归删除根目录或当前工作目录及其父目录时返回 False。
    """
    if 递归删除:
        目标 = Path(路径).resolve()
        当前目录 = Path.cwd()
        if 目标 == 目标.parent or 当前目录.is_relative_to(目标):
            return False
        shutil.rmtree(路径)
    else:
        os.rmdir(路径)
    return True


def 文件更名(原文件名: _路径, 新文件名: _路径) -> bool:
    """按移动文件的规则更名，失败返回 False。

    Args:
        原文件名: 已有文件或目录的路径。
        新文件名: 目标路径。若为已有目录，则将源文件或目录移入其中。
    """
    return 移动文件(原文件名, 新文件名)


def 文件_路径取扩展名(路径: _路径) -> str:
    """返回最后一段扩展名，包含点。无扩展名时返回空字符串。

    Args:
        路径: 要拆分的文件名或路径，例如 `备份.tar.gz`。无需文件实际存在。
    """
    # 分拣清单时只查末段，避免复制父目录。其他路径仍按系统规则拆分。
    if type(路径) is str and os.sep == "/":
        起点 = 路径.rfind("/") + 1
        点 = 路径.rfind(".", 起点)
        if 点 <= 起点:
            return ""
        # 主名全是点时，..配置 和 ... 都没有扩展名。
        if 路径[点 - 1] == "." and 路径.count(".", 起点, 点) == 点 - 起点:
            return ""
        return 路径[点:]
    return os.path.splitext(路径)[1]


def 文件_取文件名(路径: _路径, 是否需要拓展名: bool = True) -> str:
    """取得文件名。是否需要拓展名为 False 时去掉最后一段扩展名。

    Args:
        路径: 待拆分的路径。末尾若为目录分隔符，文件名为空。
        是否需要拓展名: 设为 False 仅移除最后一段扩展名，保留前面的点。

    Examples:
        from pyefun.文件 import 文件_取文件名, 文件_取扩展名, 文件_路径取扩展名

        路径 = "归档/订单.tar.gz"
        assert 文件_取文件名(路径, 是否需要拓展名=False) == "订单.tar"
        assert 文件_取扩展名(路径) == "gz"
        assert 文件_路径取扩展名(路径) == ".gz"
    """
    原路径 = os.fspath(路径)
    if type(原路径) is not str:
        # 字节串及自定义字符串仍按系统函数的切片和扩展名规则处理。
        文件名 = os.path.basename(原路径)
        return 文件名 if 是否需要拓展名 else os.path.splitext(文件名)[0]

    # POSIX 只需取最后一个斜杠后的部分。盘符和共享路径交给系统库拆分。
    文件名 = 原路径[原路径.rfind("/") + 1 :] if os.sep == "/" else os.path.basename(原路径)
    if 是否需要拓展名:
        return 文件名
    # 最后一个点前至少要有一个非点字符，避免截断 .配置、... 这类文件名。
    主名 = 文件名.rpartition(".")[0]
    return 主名 if 主名.lstrip(".") else 文件名


def 路径_取目录名(路径: _路径) -> str:
    """返回路径的最后一个分量。以分隔符结尾时返回空字符串。

    Args:
        路径: 需要提取末段的路径。例如传入 `工作区/日志` 可取得 `日志`。
    """
    return 文件_取文件名(路径)


def 文件_取目录(路径: _路径) -> str:
    """返回文件所在目录。只传文件名时返回空字符串。

    Args:
        路径: 带有文件名的路径。只按分隔符拆分，无需文件存在。
    """
    return os.path.dirname(路径)


@异常处理返回类型逻辑型
def 改变目录(路径: _路径) -> bool:
    """切换整个进程的工作目录，失败返回 False。

    Args:
        路径: 新的工作目录。切换后，进程中所有线程都会以该目录解析相对路径。
    """
    os.chdir(路径)
    return True


@异常处理返回类型逻辑型
def 改变当前进程目录(路径: _路径) -> bool:
    """调用 Unix chroot 改变进程的文件系统根目录，需要相应特权。

    此操作影响整个进程，通常无法恢复。切换工作目录请用“改变目录”。
    平台不支持或权限不足时返回 False。

    Args:
        路径: 供进程作为文件系统新根目录使用的已有目录。
    """
    if not hasattr(os, "chroot"):
        return False
    os.chroot(路径)
    return True


def 文件_检查权限(路径: _路径, 权限: int = os.F_OK) -> bool:
    """按 os.access 检查路径，结果只代表检查时的状态。

    Args:
        路径: 待检查的文件或目录。
        权限: 默认 os.F_OK 检查存在性。可按位组合 os.R_OK、os.W_OK、os.X_OK。

    Returns:
        当前进程满足指定条件时返回 True。实际读写仍需处理权限错误。
    """
    return os.access(路径, 权限)


def 文件_是否为绝对路径(路径: _路径) -> bool:
    """按当前操作系统的路径规则判断是否为绝对路径。

    Args:
        路径: 待判断的路径文本或路径对象。只检查写法，无需路径存在。
    """
    return os.path.isabs(路径)


def 文件_是否为目录(路径: _路径) -> bool:
    """判断路径是否指向已存在的目录。

    Args:
        路径: 要检查的路径。有效的目录符号链接也返回 True。
    """
    return os.path.isdir(路径)


def 文件_是否为文件(路径: _路径) -> bool:
    """判断路径是否指向已存在的普通文件。

    Args:
        路径: 要检查的路径。目录返回 False，指向普通文件的有效符号链接返回 True。
    """
    return os.path.isfile(路径)


def 文件是否存在(路径: _路径) -> bool:
    """判断文件或目录是否存在。失效的符号链接返回 False。

    Args:
        路径: 要检查的文件或目录路径。相对路径从当前工作目录算起。
    """
    return os.path.exists(路径)


def 文件_取文件大小(路径: _路径) -> int:
    """返回字节数。无法取得文件状态时抛出 OSError。

    Args:
        路径: 要查询的文件路径。符号链接按其目标文件计算。
    """
    return os.path.getsize(路径)


def 文件_获取文件信息(路径: _路径) -> tuple[float, float, int]:
    """一次查询文件的时间和大小。

    Args:
        路径: 要查询的文件或目录，可传字符串或 `Path` 对象。

    Returns:
        按顺序返回 `(上次访问时间, 上次修改时间, 字节数)`，两项时间均为 Unix 秒时间戳。

    Raises:
        OSError: 路径不存在或无法取得文件状态。
    """
    结果 = os.stat(路径)
    return 结果.st_atime, 结果.st_mtime, 结果.st_size


def 文件_修改文件时间(路径: _路径, 时间: tuple[float, float] | None) -> bool:
    """同时设置上次访问和上次修改时间。

    Args:
        路径: 要更新时间的文件或目录。
        时间: 按顺序传入 `(访问时间戳, 修改时间戳)`，单位为秒。传 None 会把两者都设为当前时间。

    Returns:
        成功时返回 True。

    Raises:
        OSError: 路径不存在或当前用户无权更新时间。
    """
    os.utime(路径, 时间)
    return True


def 取文件访问时间(路径: _路径) -> float:
    """返回上次访问的时间戳，单位为秒。

    Args:
        路径: 要查询的文件或目录，可传字符串或 `Path` 对象。
    """
    return os.path.getatime(路径)


def 取文件创建时间(路径: _路径) -> float:
    """返回 os.path.getctime 的秒级时间戳。在 Windows 通常为创建时间，Unix 为元数据变更时间。

    Args:
        路径: 要查询的文件或目录，可传字符串或 `Path` 对象。
    """
    return os.path.getctime(路径)


def 取文件修改时间(路径: _路径) -> float:
    """返回内容上次修改的时间戳，单位为秒。

    Args:
        路径: 要查询的文件或目录，可传字符串或 `Path` 对象。
    """
    return os.path.getmtime(路径)


def 文件_修改权限(路径: _路径, 权限: int = stat.S_IRWXU) -> None:
    """按 os.chmod 设置权限。Windows 主要支持只读标志，Unix 默认模式为 0o700。

    Args:
        路径: 待修改的文件或目录。
        权限: 完整权限位，例如 Unix 下 `0o600` 只允许所有者读写。

    Raises:
        OSError: 文件不存在或当前用户无权修改权限。
    """
    os.chmod(路径, 权限)


def _枚举路径(路径: _路径, 递归: bool, *, 只取目录: bool, 名称: str = "") -> list[str]:
    """先关闭当前目录，再按扫描顺序深度优先处理子目录和匹配的路径。"""
    结果: list[str] = []
    待查: list[str | list[str]] = []
    while True:
        本层: list[str | list[str]] = []
        收集 = 结果
        with os.scandir(路径) as 扫描:
            for 项 in 扫描:
                try:
                    if 项.is_dir():
                        if 只取目录:
                            收集.append(项.path)
                        if 递归 and not 项.is_symlink():
                            # 子目录之后的命中项要等该目录遍历完再加入结果。
                            收集 = []
                            本层.extend((项.path, 收集))
                    elif not 只取目录 and 项.is_file() and 名称 in 项.name:
                        收集.append(项.path)
                except OSError:
                    # 沿用 os.path.isdir/isfile 的行为，跳过无法查询的条目。
                    continue
        if 本层:
            待查.extend(reversed(本层))
        while 待查:
            内容 = 待查.pop()
            if isinstance(内容, list):
                结果.extend(内容)
            else:
                路径 = 内容
                break
        else:
            return 结果


def 文件_枚举(欲寻找的目录: _路径 = ".", name: str = ".jpg", 递归子目录: bool = True) -> list[str]:
    """返回文件名包含指定文本的文件路径。无法列出目录时抛出 OSError。

    Args:
        欲寻找的目录: 起始目录，默认为当前目录。
        name: 区分大小写的子串，空字符串匹配所有文件。
        递归子目录: 是否进入子目录，不跟随目录符号链接。
    """
    return _枚举路径(欲寻找的目录, 递归子目录, 只取目录=False, 名称=name)


def 目录_枚举(欲寻找的目录: _路径 = ".", 递归子目录: bool = True) -> list[str]:
    """列出目录路径。目录符号链接会列出，但不进入其目标。

    Args:
        欲寻找的目录: 起始目录，结果不包含起点本身。
        递归子目录: 设为 False 只返回第一层子目录。

    Raises:
        OSError: 无法打开起点或遍历中的某个目录。
    """
    return _枚举路径(欲寻找的目录, 递归子目录, 只取目录=True)


def 文件_删除(欲删除的文件名: _路径) -> bool:
    """删除文件，失败时返回 False。

    Args:
        欲删除的文件名: 要移除的文件或符号链接路径。删除目录请用 `删除目录`。
    """
    return 删除文件(欲删除的文件名)


def 文件_取扩展名(路径: _路径) -> str:
    """取得不含点的最后一段扩展名，无扩展名时返回空字符串。

    Args:
        路径: 要拆分的文件名或路径，例如 `备份.tar.gz`。无需文件实际存在。
    """
    return 文件_路径取扩展名(路径).removeprefix(".")


def 文件_更名(原文件名: _路径, 新文件名: _路径) -> bool:
    """更名文件或目录，失败时返回 False。

    Args:
        原文件名: 已有文件或目录的路径。
        新文件名: 目标路径。若为已有目录，则将源文件或目录移入其中。
    """
    return 文件更名(原文件名, 新文件名)


def 文件_取父目录(路径: _路径) -> str:
    """按 os.path.dirname 取得父目录路径。

    Args:
        路径: 要去掉末段的路径。若传入单个文件名，结果为空字符串。
    """
    return os.path.dirname(路径)


def _准备父目录(文件名: _路径) -> None:
    """只有路径带目录部分时才创建目录，兼容当前工作目录下的文件名。"""
    父目录 = 文件_取父目录(文件名)
    if 父目录:
        os.makedirs(父目录, exist_ok=True)


@异常处理返回类型逻辑型
def 文件_写出(文件名: _路径, 欲写入文件的数据: _文件内容) -> bool:
    """创建缺失的父目录后按“写到文件”的规则覆盖写入，失败返回 False。

    Args:
        文件名: 要创建或覆盖的文件路径。
        欲写入文件的数据: 字节数据直接写入，文本按 UTF-8 写入，字典和列表先转换成 JSON。

    Examples:
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from pyefun.文件 import 文件_写出, 读入文本

        with TemporaryDirectory() as 临时目录:
            文件 = Path(临时目录) / "记录" / "今天.txt"
            写入成功 = 文件_写出(文件, "已完成")
            assert 写入成功
            assert 读入文本(文件) == "已完成"
    """
    _准备父目录(文件名)
    return 写到文件(文件名, 欲写入文件的数据)


@异常处理返回类型逻辑型
def 文件_追加文本(文件名: _路径, 欲追加的文本: str) -> bool:
    """创建缺失的父目录，按 UTF-8 追加一行并写入系统换行符，失败返回 False。

    Args:
        文件名: 目标文件路径。文件不存在时会新建。
        欲追加的文本: 追加到末尾的内容，函数会额外写一个换行符。
    """
    _准备父目录(文件名)
    with open(os.fspath(文件名), "a", encoding="utf-8") as 文件:
        文件.write(str(欲追加的文本) + "\n")
    return True


@异常处理返回类型逻辑型
def 读入文本(文件名: _路径) -> str | Literal[False]:
    """一次读入整个 UTF-8 文本文件。

    Args:
        文件名: 要按 UTF-8 解码的文件路径。

    Returns:
        文件缺失和空文件都返回 `""`。其他读取或解码失败返回 False，可用 `结果 is False` 区分。
    """
    return 读入文件(文件名).decode("utf-8")


def _内容相同(文件名: _路径, 数据: bytes) -> bool:
    """逐块核对内容及文件结尾，避免在内存中保留完整的旧文件。"""
    块大小 = 256 * 1024
    with open(os.fspath(文件名), "rb") as 文件:
        if len(数据) < 块大小:
            return 文件.read(len(数据) + 1) == 数据
        位置 = 0
        while 块 := 文件.read(块大小):
            if not 数据.startswith(块, 位置):
                return False
            位置 += len(块)
        return 位置 == len(数据)


@异常处理返回类型逻辑型
def 文件_保存(文件名: _路径, 欲写入文件的数据: _文件内容) -> bool:
    """仅在文件不存在或内容有变化时写入，自动创建缺失的父目录。

    Args:
        文件名: 目标文件路径。
        欲写入文件的数据: 按“写到文件”的规则编码后与已有文件比较。

    Returns:
        写入成功或内容相同时返回 True。读取或写入失败时返回 False。
    """
    数据 = _编码文件内容(欲写入文件的数据)
    if 文件_是否为文件(文件名) and _内容相同(文件名, 数据):
        return True
    return 文件_写出(文件名, 数据)


def 文件从列表中选取存在的文件路径(路径列表: Iterable[_路径]) -> _路径:
    """按顺序返回首个存在的路径，文件和目录均可。没有匹配项时返回空字符串。

    Args:
        路径列表: 按查找优先级排列的候选路径。找到第一项后停止迭代。
    """
    return next((路径 for 路径 in 路径列表 if 文件是否存在(路径)), "")


def 路径优化(path: _路径) -> str:
    """把反斜杠视为路径分隔符，按当前操作系统规则规整相对分量和重复分隔符。

    Args:
        path: 待整理的路径。按文本处理 `.` 和 `..`，不会访问文件系统或解析符号链接。
    """
    return os.path.normpath(os.fspath(path).replace("\\", "/"))


def 目录_取文件夹大小(path: _路径) -> str:
    """累计文件字节数并按 1024 进制换算，沿用旧版超过 1000 MB 后显示 GB 的格式。

    Args:
        path: 递归统计的起始目录。遍历时会跳过无法打开的目录。

    Returns:
        带单位的文本，例如 `"1.5-MB"`。不存在或没有可统计文件时为 `"0.0-MB"`。

    Raises:
        OSError: 已列出的文件在计算大小时无法访问。
    """
    字节数 = sum(
        os.path.getsize(os.path.join(目录, 文件名))
        for 目录, _, 文件列表 in _遍历目录(path)
        for 文件名 in 文件列表
    )
    大小 = round(字节数 / 1024 / 1024, 2)
    if 大小 > 1000:
        return f"{round(大小 / 1024, 2)}-GB"
    return f"{大小}-MB"


def 路径_合并(*paths: _路径) -> str:
    """按当前平台规则合并一个或多个路径片段，绝对路径可能替换之前的片段。

    Args:
        paths: 从上级目录到文件名依次传入，例如 `路径_合并("日志", "今天.txt")`。
    """
    return os.path.join(*paths)
