"""提供可注册到 watchdog Observer 的文件系统事件处理器。使用前需安装 `pyefun[tools]` 或 watchdog。"""

from watchdog.events import FileSystemEvent, FileSystemEventHandler


class FileEventHandler(FileSystemEventHandler):
    """打印文件或目录变化。观察路径和生命周期由外部 Observer 管理。"""

    def on_moved(self, event: FileSystemEvent) -> None:
        """输出移动前后的路径。

        Args:
            event: 观察器送达的移动事件，包含原路径 src_path、目标路径 dest_path 和目录标志。
        """
        print(
            "directory" if event.is_directory else "file",
            "moved from",
            event.src_path,
            "to",
            event.dest_path,
        )

    def on_created(self, event: FileSystemEvent) -> None:
        """输出创建的路径。

        Args:
            event: 观察器送达的创建事件。src_path 是发生变化的路径，is_directory 表示是否为目录。
        """
        print("directory" if event.is_directory else "file", f"created:{event.src_path}")

    def on_deleted(self, event: FileSystemEvent) -> None:
        """输出删除的路径。

        Args:
            event: 观察器送达的删除事件。src_path 是发生变化的路径，is_directory 表示是否为目录。
        """
        print("directory" if event.is_directory else "file", f"deleted:{event.src_path}")

    def on_modified(self, event: FileSystemEvent) -> None:
        """输出内容或属性变化的路径。

        Args:
            event: 观察器送达的修改事件。src_path 是发生变化的路径，is_directory 表示是否为目录。
        """
        print("directory" if event.is_directory else "file", f"modified:{event.src_path}")
