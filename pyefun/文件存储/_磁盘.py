"""内置存储共用的路径、只读和返回值约定。后端始终收到包含配置前缀的完整键。"""

import builtins
import mimetypes
import re
import shutil
import sys
from abc import abstractmethod
from collections.abc import Iterable
from io import BytesIO, TextIOBase
from tempfile import TemporaryFile
from typing import BinaryIO

from .接口 import 文件存储接口

_保留字符 = re.compile(r'[\\:<>"|?*\x00-\x1f\x7f-\x9f]')
_保留名称 = re.compile(r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³]", re.I)


def _路径(键: str, *, 前缀: bool = False) -> str:
    """保持原始名称，拒绝会在不同平台被解释成不同位置的路径。"""
    if not isinstance(键, str):
        raise TypeError("请使用字符串形式的盘内路径")
    if _保留字符.search(键):
        raise ValueError("盘内路径包含保留字符，请用 / 分隔目录")
    各段 = 键.split("/")
    # 列举时最后一段仅用于字符串匹配，可以是未写完的“报告.”，不能作为目录打开。
    if 前缀 and 各段.pop() in {".", ".."}:
        raise ValueError("不能用点路径段列举文件")
    for 段 in 各段:
        if not 段 or 段.endswith((".", " ")) or _保留名称.fullmatch(段.partition(".")[0].rstrip()):
            raise ValueError("请使用有效的相对路径，不能包含空路径段、点路径段或保留名称")
    return 键


def _推测类型(键: str) -> str:
    if sys.version_info >= (3, 13):
        类型 = mimetypes.guess_file_type(键)[0]
    else:
        类型 = mimetypes.guess_type(键)[0]
    return 类型 or "application/octet-stream"


_分块大小 = 1024**2


def _分块写入(内容: Iterable[bytes], 输出: BinaryIO, 长度: int | None) -> None:
    已收 = 0
    for 块 in 内容:
        已收 += len(块)
        if 长度 is not None and 已收 > 长度:
            raise OSError("下载的字节数超过文件长度")
        输出.write(块)
    if 长度 is not None and 已收 != 长度:
        raise OSError("下载的字节数与文件长度不符")


class _磁盘(文件存储接口):
    def __init__(self, 只读: bool, 前缀: str = "") -> None:
        if not isinstance(只读, bool):
            raise TypeError("只读须为布尔值")
        self._只读 = 只读
        self.path_prefix = "" if 前缀 == "" else _路径(前缀.removesuffix("/")) + "/"

    def _可写(self) -> None:
        if self._只读:
            raise PermissionError("存储盘为只读")

    def _键(self, 路径: str) -> str:
        return self.path_prefix + _路径(路径)

    def put(self, key: str, data: bytes | bytearray | memoryview | BinaryIO) -> bool:
        self._可写()
        键 = self._键(key)
        if isinstance(data, (bytes, bytearray, memoryview)):
            return self._写入(键, bytes(data))
        if isinstance(data, TextIOBase) or not callable(getattr(data, "read", None)):
            raise TypeError("请传入字节数据或二进制流，保存字符串请使用写入文本")
        if hasattr(data, "seekable") and data.seekable() and data.tell() == 0:
            return self._写入(键, data)
        # SDK 可能从零重读。只暂存调用方尚未读过的部分，避免意外发送前面的内容。
        with TemporaryFile() as 副本:
            shutil.copyfileobj(data, 副本)
            副本.seek(0)
            return self._写入(键, 副本)

    def get(self, key: str) -> bytes:
        with BytesIO() as 输出:
            self._下载到(key, 输出)
            return 输出.getvalue()

    def _下载到(self, 路径: str, 输出: BinaryIO) -> None:
        self._读取(self._键(路径), 输出)

    def delete(self, key: str) -> bool:
        self._可写()
        return self._删除(self._键(key))

    def copy(self, key: str, to_key: str) -> bool:
        self._可写()
        if key == to_key:
            raise ValueError("复制的源路径和目标路径不能相同")
        return self._复制(self._键(key), self._键(to_key))

    def move(self, key: str, to_key: str) -> bool:
        # 对象存储无法原子重命名。复制返回 False 或抛出异常时都不能删除源对象。
        return self.copy(key, to_key) and self.delete(key)

    def exists(self, key: str) -> bool:
        try:
            self._信息(self._键(key))
        except (FileNotFoundError, IsADirectoryError):
            return False
        return True

    def size(self, key: str) -> int:
        return self._信息(self._键(key))[0]

    def mime_type(self, key: str) -> str:
        return self._信息(self._键(key))[1] or _推测类型(key)

    def list(self, key: str = "") -> builtins.list[str]:
        前缀 = self.path_prefix + _路径(key, 前缀=True)
        文件 = []
        for 名称 in self._列举(前缀):
            if not 名称.startswith(前缀) or 名称.endswith("/"):
                continue
            相对 = 名称.removeprefix(self.path_prefix)
            try:
                文件.append(_路径(相对))
            except ValueError:
                continue  # 过滤其他应用生成的不安全或不可移植的名称
        return sorted(文件)

    @abstractmethod
    def _写入(self, 键: str, 数据: bytes | BinaryIO) -> bool: ...

    @abstractmethod
    def _读取(self, 键: str, 输出: BinaryIO) -> None: ...

    @abstractmethod
    def _删除(self, 键: str) -> bool: ...

    @abstractmethod
    def _复制(self, 原键: str, 新键: str) -> bool: ...

    @abstractmethod
    def _信息(self, 键: str) -> tuple[int, str | None]: ...

    @abstractmethod
    def _列举(self, 前缀: str) -> Iterable[str]: ...
