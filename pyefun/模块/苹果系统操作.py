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
    """在通知中心显示指定内容。"""
    _脚本("display notification (item 2 of argv) with title (item 1 of argv)", 标题, 提示内容)


def 系统对话框(标题: str, 提示内容: str) -> None:
    """显示提醒框，等待用户确认。"""
    _脚本("display alert (item 1 of argv) message (item 2 of argv)", 标题, 提示内容)


def 系统截图() -> tuple[bool, str | None]:
    """交互式选择截图区域，成功时返回 True 和待调用方清理的临时路径。"""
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
    """按应用路径打开新实例。"""
    subprocess.run(["open", "-n", "-a", app路径], check=True)


def 文本朗读(文本: str) -> None:
    """使用系统声音朗读文本。"""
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
    """使用系统默认程序打开本地目录或文件。"""
    subprocess.run(["open", Path(路径).expanduser().absolute()], check=True)


def 打开访达下载目录() -> None:
    """在访达中打开当前用户的 Downloads 目录。"""
    打开访达("~/Downloads")


def 设置开机自启动项(软件路径: str) -> None:
    """将用户指定的应用加入登录项，可能触发系统授权。"""
    _脚本(
        'tell application "System Events" to make login item at end with properties {path:(item 1 of argv), hidden:false}',
        软件路径,
    )


def 取消开机自启动项(软件路径: str) -> None:
    """按登录项名称删除系统登录项。"""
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
    """覆盖当前用户的同名服务配置并请求重新加载，需用户授权。"""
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
    """卸载并删除当前用户的同名服务配置。"""
    路径 = _配置路径(plist文件名)
    subprocess.run(["launchctl", "unload", "-w", 路径])
    路径.unlink()


def 启动服务(服务名: str) -> None:
    """请求 launchctl 启动已注册的服务，失败时抛出异常。"""
    subprocess.run(["launchctl", "start", 服务名], check=True)


def 停止服务(服务名: str) -> None:
    """请求 launchctl 停止已注册的服务，失败时抛出异常。"""
    subprocess.run(["launchctl", "stop", 服务名], check=True)
