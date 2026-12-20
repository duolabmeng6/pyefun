"""统一的文件读写、复制、移动和查询。导入时不会创建目录或连接服务。"""

from .接口 import FileStorageInterface, 文件存储接口
from .本地 import LocalFileStorage, 本地文件存储
from .管理器 import FileStorageManager, 文件存储管理器
from .阿里云 import OSS文件存储, OSSFileStorage

__all__ = [
    "文件存储接口",
    "文件存储管理器",
    "本地文件存储",
    "OSS文件存储",
    "FileStorageInterface",
    "FileStorageManager",
    "LocalFileStorage",
    "OSSFileStorage",
]
