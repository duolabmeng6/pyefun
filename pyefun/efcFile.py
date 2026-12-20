"""efcFile 英文入口。原有示例可改用 `from pyefun import efcFile`，与中文入口共享同一实现。"""

from .文件存储 import (
    FileStorageInterface,
    FileStorageManager,
    LocalFileStorage,
    OSSFileStorage,
    QiniuFileStorage,
    S3FileStorage,
)

__all__ = [
    "FileStorageInterface",
    "FileStorageManager",
    "LocalFileStorage",
    "OSSFileStorage",
    "QiniuFileStorage",
    "S3FileStorage",
]
