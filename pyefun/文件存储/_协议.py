"""efcFile 的九个操作。自定义存储只需实现这组英文方法。"""

import builtins
from abc import ABC, abstractmethod
from typing import BinaryIO


class _英文接口(ABC):
    @abstractmethod
    def put(self, key: str, data: bytes | bytearray | memoryview | BinaryIO) -> bool: ...

    @abstractmethod
    def get(self, key: str) -> bytes: ...

    @abstractmethod
    def delete(self, key: str) -> bool: ...

    @abstractmethod
    def move(self, key: str, to_key: str) -> bool: ...

    @abstractmethod
    def copy(self, key: str, to_key: str) -> bool: ...

    @abstractmethod
    def exists(self, key: str) -> bool: ...

    @abstractmethod
    def size(self, key: str) -> int: ...

    @abstractmethod
    def list(self, key: str = "") -> builtins.list[str]: ...

    @abstractmethod
    def mime_type(self, key: str) -> str: ...


class _默认盘操作(ABC):
    """每次只取一次默认盘，显式选择其他盘不会切换它。"""

    @abstractmethod
    def get_disk(self) -> _英文接口: ...

    def put(self, key: str, data: bytes | bytearray | memoryview | BinaryIO) -> bool:
        return self.get_disk().put(key, data)

    def get(self, key: str) -> bytes:
        return self.get_disk().get(key)

    def delete(self, key: str) -> bool:
        return self.get_disk().delete(key)

    def move(self, key: str, to_key: str) -> bool:
        return self.get_disk().move(key, to_key)

    def copy(self, key: str, to_key: str) -> bool:
        return self.get_disk().copy(key, to_key)

    def exists(self, key: str) -> bool:
        return self.get_disk().exists(key)

    def size(self, key: str) -> int:
        return self.get_disk().size(key)

    def list(self, key: str = "") -> builtins.list[str]:
        return self.get_disk().list(key)

    def mime_type(self, key: str) -> str:
        return self.get_disk().mime_type(key)
