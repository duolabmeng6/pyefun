"""macOS 桌面工具，仅在调用时启动系统程序。依赖当前用户的相应权限。"""

import plistlib
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile


def 苹果系统检查是否为夜间模式() -> bool:
    """当前用户界面使用深色模式时返回 True。"""
    结果 = subprocess.run(
        ["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True, text=True
    )
    return 结果.returncode == 0 and 结果.stdout.strip().lower() == "dark"


def _脚本(操作: str, *参数: str) -> str:
    """将用户文本作为脚本参数传入，不拼接为命令。"""
    脚本 = f"on run argv\n{操作}\nend run"
    return subprocess.run(
        ["osascript", "-e", 脚本, *参数], stdout=subprocess.PIPE, text=True, check=True
    ).stdout


def 系统通知(标题: str, 提示内容: str) -> None:
    """在通知中心显示指定内容。

    Args:
        标题: 显示在通知顶部的标题。
        提示内容: 通知正文，是否可见取决于系统通知设置。
    """
    _脚本("display notification (item 2 of argv) with title (item 1 of argv)", 标题, 提示内容)


def 系统对话框(标题: str, 提示内容: str) -> None:
    """显示提醒框，等待用户确认。

    Args:
        标题: 提醒框的主标题。
        提示内容: 标题下显示的说明文字。
    """
    _脚本("display alert (item 1 of argv) message (item 2 of argv)", 标题, 提示内容)


def 系统截图() -> tuple[bool, str | None]:
    """交互式选择截图区域，成功时返回 True 和待调用方清理的临时路径。

    Returns:
        截图成功时返回 `(True, 文件路径)`，取消或未生成有效图片时返回 `(False, None)`。

    Raises:
        OSError: 无法创建临时文件或运行系统截图工具。
    """
    with NamedTemporaryFile(suffix=".png", delete=False) as 临时:
        路径 = Path(临时.name)
    try:
        结果 = subprocess.run(["screencapture", "-i", "-s", "-x", 路径])
        if not 结果.returncode and 路径.exists() and 路径.stat().st_size:
            return True, str(路径)
    except OSError:
        路径.unlink(missing_ok=True)
        raise
    路径.unlink(missing_ok=True)
    return False, None


def 启动MacOS软件(app路径: str) -> None:
    """按应用路径打开新实例。

    Args:
        app路径: 交给系统 open 命令的应用名称或应用包路径。

    Raises:
        CalledProcessError: 系统未能打开指定的应用。
    """
    subprocess.run(["open", "-n", "-a", app路径], check=True)


def 文本朗读(文本: str) -> None:
    """使用系统声音朗读文本。

    Args:
        文本: 交给系统语音合成器朗读的内容，朗读结束后返回。
    """
    _脚本("say (item 1 of argv)", 文本)


def 显示系统信息() -> str:
    """返回系统信息的 AppleScript 文本表示。"""
    return _脚本("return system info")


def 获取系统ip() -> str:
    """返回当前系统 IPv4 地址的原始输出。"""
    return _脚本("return IPv4 address of (system info)")


def 获取系统cpu信息() -> str:
    """返回 CPU 类型的原始输出。"""
    return _脚本("return CPU type of (system info)")


def 打开访达(路径: str) -> None:
    """使用系统默认程序打开本地目录或文件。

    Args:
        路径: 本地文件或目录名，支持以 `~` 代表用户主目录。

    Raises:
        CalledProcessError: 系统未能打开目标文件或目录。
    """
    subprocess.run(["open", Path(路径).expanduser().absolute()], check=True)


def 打开访达下载目录() -> None:
    """在访达中打开当前用户的 Downloads 目录。"""
    打开访达("~/Downloads")


def 设置开机自启动项(软件路径: str) -> None:
    """将用户指定的应用加入登录项，可能触发系统授权。

    Args:
        软件路径: 需经用户许可添加的应用完整路径。
    """
    _脚本(
        'tell application "System Events" to make login item at end with properties {path:(item 1 of argv), hidden:false}',
        软件路径,
    )


def 取消开机自启动项(软件路径: str) -> None:
    """按登录项名称删除系统登录项。

    Args:
        软件路径: 要移除的登录项名称。沿用旧参数名，按名称匹配。
    """
    _脚本('tell application "System Events" to delete login item (item 1 of argv)', 软件路径)


def _配置路径(名称: str) -> Path:
    """将配置限制为当前用户目录中的单个常规文件。"""
    if not 名称 or Path(名称).name != 名称:
        raise ValueError("请提供不含路径的配置名")
    路径 = Path.home() / "Library/LaunchAgents" / f"{名称}.plist"
    if 路径.is_symlink():
        raise ValueError("配置文件不能是符号链接")
    return 路径


def 使用plist文件设置开机自启动项(软件路径: str, 工作目录: str, plist文件名: str) -> None:
    """覆盖当前用户的同名服务配置并请求重新加载，需用户授权。

    Args:
        软件路径: 经用户授权运行的程序路径。
        工作目录: 运行程序时使用的工作目录。
        plist文件名: 当前用户的服务配置名称，不含目录或 `.plist` 后缀。

    Raises:
        ValueError: 名称为空、包含目录或目标是符号链接。
        OSError: 无法写入配置文件。
        CalledProcessError: 配置检查或加载失败，文件可能已经写入。
    """
    路径 = _配置路径(plist文件名)
    with 路径.open("wb") as 文件:
        plistlib.dump(
            {
                "KeepAlive": True,
                "Label": plist文件名,
                "ProgramArguments": [软件路径],
                "RunAtLoad": True,
                "WorkingDirectory": 工作目录,
            },
            文件,
        )
    subprocess.run(["plutil", 路径], check=True)
    路径.chmod(0o644)
    subprocess.run(["launchctl", "unload", "-w", 路径])
    subprocess.run(["launchctl", "load", "-w", 路径], check=True)


def 删除开机自启动项的plist文件(plist文件名: str) -> None:
    """卸载并删除当前用户的同名服务配置。

    Args:
        plist文件名: 当前用户的服务配置名称，不含目录或 `.plist` 后缀。

    Raises:
        ValueError: 名称为空、包含目录或目标是符号链接。
        FileNotFoundError: 指定的服务配置文件不存在。
    """
    路径 = _配置路径(plist文件名)
    subprocess.run(["launchctl", "unload", "-w", 路径])
    路径.unlink()


def 启动服务(服务名: str) -> None:
    """请求 launchctl 启动已注册的服务，失败时抛出异常。

    Args:
        服务名: 已注册服务的标签，即配置里的 Label 字段。

    Raises:
        CalledProcessError: 系统服务管理器返回非零退出码。
    """
    subprocess.run(["launchctl", "start", 服务名], check=True)


def 停止服务(服务名: str) -> None:
    """请求 launchctl 停止已注册的服务，失败时抛出异常。

    Args:
        服务名: 已注册服务的标签，即配置里的 Label 字段。

    Raises:
        CalledProcessError: 系统服务管理器返回非零退出码。
    """
    subprocess.run(["launchctl", "stop", 服务名], check=True)
