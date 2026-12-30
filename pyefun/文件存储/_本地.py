"""本地路径只允许普通文件。支持目录描述符的平台逐层固定已打开的父目录。"""

import os
import secrets
import shutil
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

from ._磁盘 import _分块写入, _分块大小, _推测类型, _磁盘, _路径

_目录描述符 = (
    os.open in os.supports_dir_fd
    and os.scandir in os.supports_fd
    and hasattr(os, "O_NOFOLLOW")
    and hasattr(os, "O_DIRECTORY")
)
_打开选项 = getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)


def _是链接(信息: os.stat_result) -> bool:
    return stat.S_ISLNK(信息.st_mode) or bool(
        getattr(信息, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _检查目录(目录: Path) -> os.stat_result:
    信息 = 目录.lstat()
    if _是链接(信息) or not stat.S_ISDIR(信息.st_mode):
        raise NotADirectoryError(目录)
    return 信息


def _普通文件(名称: Path, 描述符: int | None) -> os.stat_result:
    信息 = os.stat(名称, dir_fd=描述符, follow_symlinks=False)
    if stat.S_ISDIR(信息.st_mode):
        raise IsADirectoryError(名称)
    if _是链接(信息) or not stat.S_ISREG(信息.st_mode):
        raise PermissionError("存储盘只允许普通文件")
    return 信息


def _目标检查(名称: Path, 描述符: int | None) -> os.stat_result | None:
    try:
        return _普通文件(名称, 描述符)
    except FileNotFoundError:
        return None


class _本地操作(_磁盘):
    def __init__(self, 根目录: str | Path, 只读: bool):
        super().__init__(只读)
        if not 根目录:
            raise ValueError("请指定存储根目录")
        self._根 = Path(根目录).absolute()
        if not 只读:
            self._根.mkdir(parents=True, exist_ok=True)
        self._身份 = _检查目录(self._根)
        self.storage_path = os.path.join(str(self._根), "")

    @contextmanager
    def _目录(self, 相对: str, 创建: bool = False) -> Iterator[tuple[Path, int | None]]:
        """返回供 os.* 使用的目录和 dir_fd。Windows 逐层检查重解析点。"""
        目录 = self._根
        描述符 = None
        try:
            if _目录描述符:
                标志 = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                描述符 = os.open(目录, 标志)
                信息 = os.fstat(描述符)
                目录 = Path(".")
            else:
                信息 = _检查目录(目录)
            if not os.path.samestat(self._身份, 信息):
                raise PermissionError("存储根目录已被替换")
            for 部分 in Path(相对).parts:
                下层 = 目录 / 部分
                if 创建:
                    try:
                        os.mkdir(下层, dir_fd=描述符)
                    except FileExistsError:
                        pass
                if 描述符 is None:
                    _检查目录(下层)
                    目录 = 下层
                else:
                    上层 = 描述符
                    描述符 = os.open(下层, 标志, dir_fd=上层)
                    os.close(上层)
            yield 目录, 描述符
        finally:
            if 描述符 is not None:
                os.close(描述符)

    @contextmanager
    def _定位(self, 键: str, 创建: bool = False) -> Iterator[tuple[Path, int | None]]:
        父目录, _, 名称 = 键.rpartition("/")
        with self._目录(父目录, 创建) as (目录, 描述符):
            yield 目录 / 名称, 描述符

    @contextmanager
    def _打开(self, 键: str) -> Iterator[BinaryIO]:
        with self._定位(键) as (名称, 目录):
            原件 = _普通文件(名称, 目录)
            标志 = os.O_RDONLY | _打开选项 | getattr(os, "O_NONBLOCK", 0)
            with os.fdopen(os.open(名称, 标志, dir_fd=目录), "rb") as 文件:
                if not os.path.samestat(原件, os.fstat(文件.fileno())):
                    raise PermissionError("打开时文件已被替换")
                yield 文件

    @contextmanager
    def _暂存(self, 键: str) -> Iterator[BinaryIO]:
        """同目录写完再替换，全程使用已检查的父目录。"""
        with self._定位(键, True) as (目标, 目录):
            原件 = _目标检查(目标, 目录)
            临时 = 目标.with_name(".pyefun-" + secrets.token_hex(16))
            标志 = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _打开选项
            句柄 = os.open(临时, 标志, 0o600, dir_fd=目录)
            try:
                with os.fdopen(句柄, "wb") as 文件:
                    if 原件 is not None and hasattr(os, "fchmod"):
                        os.fchmod(文件.fileno(), 原件.st_mode & 0o777)
                    yield 文件
                os.replace(临时, 目标, src_dir_fd=目录, dst_dir_fd=目录)
            except BaseException:
                os.unlink(临时, dir_fd=目录)
                raise

    def _写入(self, 键: str, 数据: bytes | BinaryIO) -> bool:
        with self._暂存(键) as 文件:
            if isinstance(数据, bytes):
                文件.write(数据)
            else:
                shutil.copyfileobj(数据, 文件)
        return True

    def _读取(self, 键: str, 输出: BinaryIO) -> None:
        with self._打开(键) as 文件:
            长度 = os.fstat(文件.fileno()).st_size
            _分块写入(iter(lambda: 文件.read(_分块大小), b""), 输出, 长度)

    def _删除(self, 键: str) -> bool:
        with self._定位(键) as (名称, 目录):
            _普通文件(名称, 目录)
            os.unlink(名称, dir_fd=目录)
        return True

    def _复制(self, 原键: str, 新键: str) -> bool:
        with self._打开(原键) as 源:
            return self._写入(新键, 源)

    def move(self, key: str, to_key: str) -> bool:
        self._可写()
        if key == to_key:
            raise ValueError("移动的源路径和目标路径不能相同")
        源, 目标 = self._键(key), self._键(to_key)
        with self._定位(源) as (原名, 原目录):
            _普通文件(原名, 原目录)
            with self._定位(目标, True) as (新名, 新目录):
                _目标检查(新名, 新目录)
                os.replace(原名, 新名, src_dir_fd=原目录, dst_dir_fd=新目录)
        return True

    def _信息(self, 键: str) -> tuple[int, None]:
        with self._定位(键) as (名称, 目录):
            return _普通文件(名称, 目录).st_size, None

    def mime_type(self, key: str) -> str:
        # 与 efcFile 一致，本地只根据扩展名判断，文件可以尚未写入。
        return _推测类型(self._键(key))

    def _列举(self, 前缀: str) -> Iterator[str]:
        待查 = [前缀.rpartition("/")[0]]
        while 待查:
            当前 = 待查.pop()
            try:
                with (
                    self._目录(当前) as (目录, 描述符),
                    os.scandir(目录 if 描述符 is None else 描述符) as 项目,
                ):
                    for 项 in 项目:
                        名称 = f"{当前}/{项.name}" if 当前 else 项.name
                        if not 名称.startswith(前缀):
                            continue
                        try:
                            # 不跟随符号链接。Windows 还需排除目录联接等重解析点。
                            if os.name == "nt" and _是链接(项.stat(follow_symlinks=False)):
                                continue
                            if 项.is_file(follow_symlinks=False):
                                yield 名称  # 文件的完整相对路径由基类 list 统一校验。
                            elif 项.is_dir(follow_symlinks=False):
                                _路径(项.name)
                                待查.append(名称)
                        except (ValueError, FileNotFoundError):
                            continue
            except FileNotFoundError:
                continue
