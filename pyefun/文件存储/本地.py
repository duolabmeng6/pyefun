"""用一个独立目录保存文件。只用标准库，支持中文路径、嵌套目录和只读访问。"""

from pathlib import Path

from ._本地 import _本地操作


class 本地文件存储(_本地操作):
    """将相对路径限制在指定根目录内。操作仅针对普通文件，拒绝跟随目录内的符号链接。

    Examples:
        from tempfile import TemporaryDirectory
        from pyefun.文件存储 import 本地文件存储

        with TemporaryDirectory() as 目录:
            盘 = 本地文件存储(目录)
            盘.写入文本("报告/周报.txt", "已完成")
            assert 盘.读取文本("报告/周报.txt") == "已完成"
    """

    def __init__(self, 根目录: str | Path = "./storage/", *, 只读: bool = False) -> None:
        """创建本地存储。用临时文件写完后替换目标，复制中断时保留已有文件。

        Args:
            根目录: 应用管理的目录。初始化时固定为绝对路径。可写时自动创建缺失的目录。
            只读: 设为 True 时仅访问已有目录，禁止写入、复制、移动和删除。
        """
        super().__init__(根目录, 只读)


class LocalFileStorage(本地文件存储):
    """保留 efcFile 本地存储的英文构造参数。"""

    def __init__(self, storage_path: str | Path = "./storage/", *, read_only: bool = False):
        """创建本地盘。

        Args:
            storage_path: 存储目录。
            read_only: 是否仅允许读取已有的文件。
        """
        super().__init__(storage_path, 只读=read_only)
