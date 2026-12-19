"""提供可注册到 watchdog Observer 的文件系统事件处理器。"""

from watchdog.events import FileSystemEvent, FileSystemEventHandler


class FileEventHandler(FileSystemEventHandler):
    """打印文件或目录变化。观察路径和生命周期由外部 Observer 管理。"""

    def on_moved(self, event: FileSystemEvent) -> None:
        """输出移动前后的路径。"""
        print(
            "directory" if event.is_directory else "file",
            "moved from",
            event.src_path,
            "to",
            event.dest_path,
        )

    def on_created(self, event: FileSystemEvent) -> None:
        """输出创建的路径。"""
        print("directory" if event.is_directory else "file", f"created:{event.src_path}")

    def on_deleted(self, event: FileSystemEvent) -> None:
        """输出删除的路径。"""
        print("directory" if event.is_directory else "file", f"deleted:{event.src_path}")

    def on_modified(self, event: FileSystemEvent) -> None:
        """输出内容或属性变化的路径。"""
        print("directory" if event.is_directory else "file", f"modified:{event.src_path}")
