"""按名称注册多个存储盘。直接读写使用默认盘，也可以每次指定一个盘。"""

from typing import BinaryIO, Self

from ._协议 import _默认盘操作
from .接口 import 文件存储接口


def _检查名称(名称: str) -> None:
    if not isinstance(名称, str) or not 名称.strip():
        raise ValueError("存储名称不能为空")


class 文件存储管理器(_默认盘操作, 文件存储接口):
    """管理器继承文件存储接口。各盘独立配置，选择盘时不会复制文件或修改默认盘。"""

    def __init__(self, 默认存储: str = "local") -> None:
        """新建空管理器。用 `注册` 添加对应的存储后即可直接调用 `写入` 等操作。

        Args:
            默认存储: 默认使用的盘名称。
        """
        _检查名称(默认存储)
        self.current_storage = 默认存储
        self.storages: dict[str, 文件存储接口] = {}

    def 注册(self, 名称: str, 存储: 文件存储接口) -> Self:
        """注册存储盘。重复注册会替换该名称对应的盘，原盘的文件不变。

        Args:
            名称: 非空的存储名称。
            存储: 本地或云端存储实例，也可传入实现九个英文操作的自定义盘。

        Returns:
            当前管理器，便于连续注册多个盘。
        """
        _检查名称(名称)
        if 存储 is self:
            raise ValueError("不能把管理器自身注册成存储盘")
        self.storages[名称] = 存储
        return self

    def 磁盘(self, 名称: str | None = None) -> 文件存储接口:
        """按名称取得存储盘。

        Args:
            名称: 已注册的名称，省略时使用默认盘。

        Returns:
            相应的存储实例。

        Raises:
            ValueError: 指定的盘尚未注册。
        """
        选择 = self.current_storage if 名称 is None else 名称
        if 选择 not in self.storages:
            raise ValueError(f"存储盘尚未注册 {选择}")
        return self.storages[选择]

    def 设置默认存储(self, 名称: str) -> Self:
        """将默认盘切换到已经注册的盘。

        Args:
            名称: 已注册的存储名称。

        Returns:
            当前管理器。名称无效时抛出 ValueError，原默认盘不变。
        """
        self.磁盘(名称)
        self.current_storage = 名称
        return self

    def _下载到(self, 路径: str, 输出: BinaryIO) -> None:
        盘 = self.磁盘()
        if isinstance(盘, 文件存储接口):
            盘._下载到(路径, 输出)
        else:
            输出.write(盘.get(路径))

    def _临时链接(self, 路径: str, 有效秒数: int) -> str:
        盘 = self.磁盘()
        if hasattr(盘, "取临时链接"):
            return 盘.取临时链接(路径, 有效秒数)
        return super()._临时链接(路径, 有效秒数)

    def set_storage(self, storage_name: str, storage: 文件存储接口) -> Self:
        """使用 efcFile 的英文关键字注册存储盘。

        Args:
            storage_name: 存储名称。
            storage: 存储实例。

        Returns:
            当前管理器。
        """
        return self.注册(storage_name, storage)

    def disk(self, storage_name: str) -> 文件存储接口:
        """使用 efcFile 的英文关键字取得存储盘。

        Args:
            storage_name: 已注册的名称。

        Returns:
            指定的存储实例。
        """
        return self.磁盘(storage_name)

    def get_disk(self) -> 文件存储接口:
        """取得当前默认盘。

        Returns:
            默认的存储实例。
        """
        return self.磁盘()


class FileStorageManager(文件存储管理器):
    """兼容 efcFile 的构造参数与管理器操作。"""

    def __init__(self, default_storage: str) -> None:
        """创建空管理器。

        Args:
            default_storage: 默认存储名称。
        """
        super().__init__(default_storage)
