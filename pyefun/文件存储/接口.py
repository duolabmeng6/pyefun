"""文件存储的通用操作。盘和管理器都能使用下列中文方法与对应的 efcFile 英文方法。"""

import os
from pathlib import Path
from typing import BinaryIO

from ..核心支持库._安全写入 import _安全新建, _安全覆盖, _文件路径
from ._协议 import _英文接口


class 文件存储接口(_英文接口):
    """在存储盘内使用相对路径，目录之间以 `/` 分隔。

    内置存储拒绝绝对路径、反斜杠、空路径段、`.`、`..` 和系统保留名称。
    使用只读盘时，写入、删除、复制、移动会抛出 PermissionError。其他失败会抛出异常。
    自定义存储可以继承本类并实现 put、get、delete、move、copy、exists、size、list、mime_type。
    """

    def 写入(self, 路径: str, 数据: bytes | bytearray | memoryview | BinaryIO) -> bool:
        """写入或替换一个文件，对应 `put(key, data)`。保存文本请用 `写入文本`。

        Args:
            路径: 包含文件名的盘内相对路径。
            数据: 字节数据或以二进制方式打开的流，允许长度为零。流从当前位置读取，
                用完仍由调用方关闭。不可定位或已经读过一部分的流会暂存到临时文件。

        Returns:
            成功返回 True。
        """
        return self.put(路径, 数据)

    def 上传文件(self, 本地路径: str | Path, 目标路径: str) -> bool:
        """将本地普通文件写入存储盘。内置存储按流读取，文件可大于可用内存。

        Args:
            本地路径: 已存在的本地源文件，由本方法负责打开和关闭。
            目标路径: 含文件名的盘内相对路径。已有同名对象可能被覆盖。

        Returns:
            成功返回 True。以服务商的对象大小和单次请求限制为准。

        Raises:
            FileNotFoundError: 找不到本地普通文件。
            PermissionError: 目标盘只读或没有文件读取权限。
        """
        源 = _文件路径(os.fspath(本地路径))
        if not 源.is_file():
            raise FileNotFoundError(f"找不到本地普通文件 {源}")
        with 源.open("rb") as 文件:
            return self.put(目标路径, 文件)

    def 下载文件(self, 路径: str, 保存地址: str | Path, *, 覆盖: bool = False) -> Path:
        """将盘内文件保存到本地。内置存储分块下载，传输成功后才写入目标位置。

        Args:
            路径: 含文件名的盘内相对路径。可以从只读盘下载。
            保存地址: 本地目标文件名，父目录须已存在。
            覆盖: 传 True 允许替换已有普通文件，拒绝替换符号链接、设备和目录。

        Returns:
            保存后的本地绝对路径。传输失败时保留原文件，清理临时文件。

        Raises:
            FileExistsError: 已有同名文件且未允许覆盖。
            OSError: 传输长度与已知文件大小不符或本地写入失败。
        """
        if not isinstance(覆盖, bool):
            raise TypeError("覆盖须为布尔值")
        目标 = _文件路径(os.fspath(保存地址)).absolute()
        写入 = _安全覆盖(目标, 仅普通文件=True) if 覆盖 else _安全新建(目标)
        with 写入 as 临时, 临时.open("wb") as 文件:
            self._下载到(路径, 文件)
        return 目标

    def _下载到(self, 路径: str, 输出: BinaryIO) -> None:
        # 兼容只实现原来九个操作的 efcFile 自定义盘。
        输出.write(self.get(路径))

    def 取临时链接(self, 路径: str, 有效秒数: int = 300) -> str:
        """为 OSS、S3 或七牛的私有文件生成临时下载链接。只读盘也支持。

        Args:
            路径: 含文件名的盘内相对路径，使用原始名称，无需提前编码。
            有效秒数: 从生成时算起，允许 1 到 604800 秒。凭据提前失效时链接也可能失效。

        Returns:
            含签名的下载地址。生成链接不会检查文件是否存在。请勿将地址写入日志。

        Raises:
            ValueError: 有效秒数不在范围内或盘内路径无效。
            NotImplementedError: 本地盘或自定义盘不提供临时链接。
        """
        if (
            isinstance(有效秒数, bool)
            or not isinstance(有效秒数, int)
            or not 1 <= 有效秒数 <= 604800
        ):
            raise ValueError("有效秒数必须是 1 到 604800 之间的整数")
        return self._临时链接(路径, 有效秒数)

    def _临时链接(self, 路径: str, 有效秒数: int) -> str:
        raise NotImplementedError("此存储盘不支持临时下载链接")

    def 读取(self, 路径: str) -> bytes:
        """读取完整的二进制内容，对应 `get(key)`。大文件可改用 `下载文件` 分块保存。

        Args:
            路径: 盘内文件路径。

        Returns:
            文件字节。空文件返回 `b""`，找不到文件会抛出异常。
        """
        return self.get(路径)

    def 写入文本(self, 路径: str, 文本: str, 编码: str = "utf-8") -> bool:
        """按指定编码写入或替换文本文件。

        Args:
            路径: 盘内文件路径。
            文本: 要保存的字符串。
            编码: Python 支持的文本编码，例如 gbk。

        Returns:
            成功返回 True。编码失败时保留已有文件。
        """
        return self.put(路径, 文本.encode(编码))

    def 读取文本(self, 路径: str, 编码: str = "utf-8") -> str:
        """读取并解码完整文件，保留原换行符。

        Args:
            路径: 盘内文件路径。
            编码: 文件使用的文本编码。

        Returns:
            解码后的字符串。遇到不符合指定编码的字节时抛出 UnicodeDecodeError。
        """
        return self.get(路径).decode(编码)

    def 删除(self, 路径: str) -> bool:
        """删除单个文件，对应 `delete(key)`。

        Args:
            路径: 盘内文件路径。不能用空路径删除整盘。

        Returns:
            删除成功返回 True。对缺失文件的处理由后端决定。
        """
        return self.delete(路径)

    def 复制(self, 路径: str, 目标路径: str) -> bool:
        """在同一盘内复制文件，对应 `copy(key, to_key)`。可替换已有目标。

        Args:
            路径: 原文件路径。
            目标路径: 包含新文件名的盘内路径，须与原路径不同。

        Returns:
            成功返回 True，原文件保持不变。
        """
        return self.copy(路径, 目标路径)

    def 移动(self, 路径: str, 目标路径: str) -> bool:
        """在同一盘内移动或更名，对应 `move(key, to_key)`。可替换已有目标。

        Args:
            路径: 原文件路径。
            目标路径: 包含新文件名的盘内路径，须与原路径不同。

        Returns:
            成功返回 True。云端复制成功后才会删除原件，删除失败时可能同时保留两份。
        """
        return self.move(路径, 目标路径)

    def 存在(self, 路径: str) -> bool:
        """判断文件是否存在，对应 `exists(key)`。

        Args:
            路径: 盘内文件路径。

        Returns:
            存在返回 True，文件缺失返回 False。不能确定时抛出异常。
        """
        return self.exists(路径)

    def 取大小(self, 路径: str) -> int:
        """查询文件的字节数，对应 `size(key)`。

        Args:
            路径: 盘内文件路径。

        Returns:
            文件字节数，空文件为 0。
        """
        return self.size(路径)

    def 取MIME类型(self, 路径: str) -> str:
        """查询媒体类型，对应 `mime_type(key)`。

        Args:
            路径: 盘内文件路径。

        Returns:
            优先使用存储服务的类型，其次按扩展名推测，未知时返回 application/octet-stream。
        """
        return self.mime_type(路径)

    def 列举(self, 前缀: str = "") -> list[str]:
        """递归列举文件，对应 `list(key)`。使用目录前缀时请在末尾加 `/`。

        Args:
            前缀: 路径的开头部分。空字符串列出全部文件，`报告/` 只匹配该目录中的文件。

        Returns:
            按名称排序的盘内相对路径列表，可将每项直接交给 `读取`。
        """
        return self.list(前缀)


FileStorageInterface = 文件存储接口
