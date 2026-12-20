"""文件存储的通用操作。盘和管理器都能使用下列中文方法与对应的 efcFile 英文方法。"""

import os
from pathlib import Path
from typing import BinaryIO

from ..核心支持库._安全写入 import _文件路径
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

    def 读取(self, 路径: str) -> bytes:
        """读取完整的二进制内容，对应 `get(key)`。请为大文件预留内存。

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
