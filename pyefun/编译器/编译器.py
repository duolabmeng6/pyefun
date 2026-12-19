"""在本机运行可信脚本，调用已安装的 PyInstaller 或 Nuitka 打包。

导入模块不会执行命令、安装工具或修改环境。命令字符串保留 Shell 语义，
内部命令使用参数列表。旧版工具包的目录名 bulidLib 保持原拼写。
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import sysconfig
from collections.abc import Callable, Sequence
from importlib.machinery import PathFinder
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from threading import Lock
from typing import Literal

from pyefun.核心支持库.公用函数 import _动态导包, 异常处理返回类型逻辑型
from pyefun.核心支持库.磁盘操作 import 取运行目录, 路径优化

_路径 = str | os.PathLike[str]
_命令 = str | Sequence[str]
_结果 = str | Literal[False]


class 编译器配置类:
    """编译器配置。Windows 默认查找易函数视窗编程系统内的 MinGW。"""

    默认编译器路径 = "C:/efun_view_system/bulidLib/mingw64/bin"


class 日志类:
    """把编译记录发给指定的回调函数，默认打印到标准输出。"""

    回调日志函数: Callable[[str], object] = staticmethod(print)

    def 设置日志回调函数(self, fc: Callable[[str], object]) -> None:
        """设置接收单条日志文本的函数。

        Args:
            fc: 接收一个字符串参数的可调用对象，例如 `列表.append`。返回值会被忽略。
        """
        self.回调日志函数 = fc

    def 输出(self, info: str) -> None:
        """将消息发送到当前回调。

        Args:
            info: 原样传给回调的单条日志文本。
        """
        self.回调日志函数(info)


编译器配置 = 编译器配置类()
日志 = 日志类()
pid: int | None = None
上一次依赖 = ""
_当前进程: subprocess.Popen[str] | None = None
_进程锁 = Lock()


def _工具目录() -> Path:
    """返回旧版工具包目录，不在导入时要求该目录存在。"""
    return Path(取运行目录()).resolve() / "bulidLib"


@异常处理返回类型逻辑型
def 结束进程和子进程(pid: int) -> None | Literal[False]:
    """仅终止当前程序启动的后代进程树。需要可选依赖 psutil。

    Args:
        pid: 要停止的进程号，禁止指定系统进程、当前进程或无关进程。

    Returns:
        成功时返回 None，无法确认归属、权限不足或进程已退出时返回 False。
    """
    if pid <= 1 or pid == os.getpid():
        return False
    psutil = _动态导包("psutil")
    目标 = psutil.Process(pid)
    if psutil.Process() not in 目标.parents():
        return False
    for 子进程 in reversed(目标.children(recursive=True)):
        try:
            子进程.terminate()
        except psutil.NoSuchProcess:
            continue
    目标.kill()
    return None


def _停止(进程: subprocess.Popen[str]) -> None:
    """优先结束后代进程树，缺少 psutil 时仍可按进程句柄停止直接子进程。"""
    if 进程.poll() is None and 结束进程和子进程(进程.pid) is False:
        进程.kill()


def 停止运行() -> None:
    """请求停止最近启动且仍在运行的任务。如果任务已退出，不再按旧进程号操作。"""
    with _进程锁:
        进程 = _当前进程
    if 进程 is not None:
        _停止(进程)


def _执行(
    cmd: _命令,
    输出: bool = False,
    环境变量PATH: _路径 = "",
    timeout: float = 120,
    cwd: _路径 = "",
    *,
    检查退出码: bool = False,
) -> _结果:
    """合并标准输出和错误流。编译命令需要确认退出码，依赖诊断则需要保留失败文本。"""
    global pid, _当前进程

    目录 = _工具目录()
    工作目录 = cwd or (目录 if 目录.is_dir() else None)
    环境 = os.environ.copy()
    工具路径 = 环境变量PATH or (编译器配置.默认编译器路径 if os.name == "nt" else "")
    if 工具路径:
        环境["PATH"] = os.pathsep.join(filter(None, (os.fspath(工具路径), 环境.get("PATH"))))
    with subprocess.Popen(
        cmd,
        shell=isinstance(cmd, str),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        encoding="utf-8",
        errors="replace",
        env=环境,
        cwd=工作目录,
    ) as 进程:
        with _进程锁:
            _当前进程 = 进程
            pid = 进程.pid
        try:
            文本, _ = 进程.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _停止(进程)
            日志.输出(f"运行超过 {timeout} 秒，已请求停止")
            return False
        finally:
            with _进程锁:
                if _当前进程 is 进程:
                    _当前进程 = None
                    pid = None
        if 输出:
            for 行 in 文本.splitlines():
                日志.输出(行)
        if 检查退出码 and 进程.returncode:
            日志.输出(f"命令失败，退出码 {进程.returncode}")
            return False
        return 文本


def 运行命令(
    cmd: _命令, 输出: bool = False, 环境变量PATH: _路径 = "", timeout: float = 120, cwd: _路径 = ""
) -> _结果:
    """运行命令，在超时前收集标准输出和错误文本。

    Args:
        cmd: 建议传程序与参数列表。字符串会交给 Shell，只能传可信命令。
        输出: 是否在命令完成后按行发送日志。
        环境变量PATH: 子进程 PATH 前缀，默认使用 Windows 编译器配置。
        timeout: 最长等待秒数。
        cwd: 工作目录。未指定时优先使用随附工具目录，否则继承当前工作目录。

    Returns:
        超时返回 False，其他情况返回合并文本，包括退出码非零时的诊断。

    Raises:
        OSError: 无法启动命令或工作目录不存在。
    """
    return _执行(cmd, 输出, 环境变量PATH, timeout, cwd)


def 取gcc版本() -> str:
    """从 gcc -v 取得版本号。无法运行或识别时返回“没有找到gcc”。"""
    try:
        结果 = 运行命令(["gcc", "-v"])
    except OSError:
        结果 = False
    匹配 = re.search(r"(?m)^gcc version (\S+)", 结果 or "")
    return 匹配[1] if 匹配 else "没有找到gcc"


def 取nuitka版本() -> str:
    """返回当前 Python 的 Nuitka 版本号，未安装时返回“没有找到nuitka”。"""
    try:
        结果 = 运行命令([取python执行路径(), "-m", "nuitka", "--version"])
    except OSError:
        结果 = False
    匹配 = re.search(r"(?m)^\d+\.\d+[^\s]*", 结果 or "")
    return 匹配[0] if 匹配 else "没有找到nuitka"


def 取python执行路径() -> str:
    """返回当前解释器路径。打包环境改用 PATH 中的 Python，找不到时返回“没有找到python”。"""
    if getattr(sys, "frozen", False):
        return shutil.which("python") or "没有找到python"
    return sys.executable or "没有找到python"


def 取python版本() -> str:
    """取得编译用解释器的版本文本，例如 Python 3.11.0。"""
    if getattr(sys, "frozen", False):
        结果 = 运行命令([取python执行路径(), "-V"])
        return (结果 or "").strip()
    return f"Python {sys.version.split()[0]}"


def 取pythonSitePackages目录() -> str:
    """取得纯 Python 包安装目录，兼容已移除 distutils 的 Python 版本。"""
    if getattr(sys, "frozen", False):
        结果 = 运行命令(
            [取python执行路径(), "-c", "import sysconfig;print(sysconfig.get_path('purelib'))"]
        )
        return (结果 or "").strip()
    return sysconfig.get_path("purelib")


def _切换控制台(显示: bool) -> None:
    """仅在 Windows 下操作已存在的控制台窗口。"""
    if sys.platform == "win32":
        import ctypes

        取句柄 = ctypes.windll.kernel32.GetConsoleWindow
        取句柄.restype = ctypes.c_void_p
        句柄 = 取句柄()
        if 句柄:
            ctypes.windll.user32.ShowWindow(ctypes.c_void_p(句柄), int(显示))


def 隐藏控制台窗口() -> None:
    """隐藏 Windows 控制台，其他系统不执行操作。"""
    _切换控制台(False)


def 显示控制台窗口() -> None:
    """显示 Windows 控制台，其他系统不执行操作。"""
    _切换控制台(True)


def 运行设计好的文件(文件路径: _路径) -> None:
    """用编译环境的 Python 运行可信脚本，结束后按行记录输出。

    Args:
        文件路径: 可信 Python 脚本的路径。执行时以脚本父目录为工作目录。

    Returns:
        不返回脚本输出或退出码。如需检查输出，请直接使用 `运行命令`。

    Raises:
        OSError: 无法启动解释器或脚本所在目录不可用。
    """
    脚本 = Path(文件路径).resolve()
    运行命令([取python执行路径(), str(脚本)], 输出=True, cwd=脚本.parent)


def 解压7z(压缩包: _路径, 文件路径: _路径) -> None:
    """使用工具包中的 7z 或 PATH 中的 7z 解压可信归档。

    Args:
        压缩包: 可信的本地压缩包路径。
        文件路径: 解压的目标目录，保留归档内的目录结构，已存在的文件会跳过。

    Raises:
        OSError: 无法启动 7z、解压命令以非零状态退出或执行超时。
    """
    随附程序 = _工具目录() / "7-Zip" / "7z.exe"
    程序 = str(随附程序) if 随附程序.is_file() else "7z"
    参数 = [程序, "x", str(Path(压缩包).resolve()), f"-o{Path(文件路径).resolve()}", "-aos", "-r"]
    if _执行(参数, 检查退出码=True) is False:
        raise OSError("7z 解压失败")


def _发行元数据参数(选项: str) -> list[str]:
    """打包后没有源码目录的 pyproject.toml，须随产物附上已安装的发行版本信息。"""
    try:
        distribution("pyefun")
    except PackageNotFoundError:
        # 直接从源码调用时仍允许打包不依赖 PyEfun 的脚本。
        return []
    return [f"{选项}=pyefun"]


def 编译_pyinstaller(文件路径: _路径) -> _结果:
    """用 PyInstaller 在脚本目录打包为单个可执行文件。

    编译环境中需要安装 PyInstaller。打包引用 PyEfun 的脚本时，请先安装本包，供产物读取发行版本。

    Args:
        文件路径: 要生成单个可执行文件的 Python 入口脚本路径。相对路径以当前目录为准。

    Returns:
        成功时返回合并的命令输出，命令以非零状态退出或超过 120 秒时返回 False。

    Raises:
        OSError: 无法启动解释器或脚本所在目录不可用。
    """
    脚本 = Path(文件路径).resolve()
    参数 = [取python执行路径(), "-m", "PyInstaller", "-F"]
    参数.extend(_发行元数据参数("--copy-metadata"))
    return _执行(
        [*参数, str(脚本)],
        输出=True,
        cwd=脚本.parent,
        检查退出码=True,
    )


def 设置系统PATH环境变量(value: _路径) -> None:
    """向当前进程和后续子进程的 PATH 追加目录，不持久修改用户或系统设置。

    Args:
        value: 待添加的工具目录。空路径或 PATH 中已有的相同路径会被跳过。
    """
    路径 = os.fspath(value)
    列表 = os.environ.get("PATH", "").split(os.pathsep)
    if 路径 and 路径 not in 列表:
        os.environ["PATH"] = os.pathsep.join(filter(None, [*列表, 路径]))


def _定位模块所在路径(modelName: str) -> str:
    """沿模块搜索路径逐层查找文件，避免导入目标模块或执行其初始化代码。"""
    路径 = None
    名称 = ""
    for 部分 in modelName.split("."):
        if not 部分.isidentifier():
            return ""
        名称 = f"{名称}.{部分}" if 名称 else 部分
        说明 = PathFinder.find_spec(名称, 路径)
        if 说明 is None:
            return ""
        if 名称 == modelName:
            return 说明.origin or ""
        路径 = 说明.submodule_search_locations
        if 路径 is None:
            return ""
    return ""


def 定位模块所在路径(modelName: str) -> str:
    """查找模块文件绝对路径，支持点分名称。内建模块、非法名称或未找到时返回空字符串。

    Args:
        modelName: Python 导入名，例如 `pyefun.数据处理`。填写包名时查找该包的入口文件。

    Examples:
        from pathlib import Path
        from pyefun.编译器 import 定位模块所在路径

        入口 = 定位模块所在路径("pyefun.数据处理")
        assert Path(入口).name == "__init__.py"
        assert Path(入口).is_file()
    """
    if getattr(sys, "frozen", False):
        if not all(部分.isidentifier() for 部分 in modelName.split(".")):
            return ""
        目录 = 取pythonSitePackages目录()
        if not 目录:
            return ""
        基础 = Path(目录).joinpath(*modelName.split("."))
        for 文件 in (基础 / "__init__.py", 基础.with_suffix(".py")):
            if 文件.is_file():
                return str(文件)
        return ""
    return _定位模块所在路径(modelName)


def cmd回显模式(cmd: _命令) -> _结果:
    """在五秒内收集程序的诊断输出。Windows 优先使用易函数附带的 cmdrt.exe。

    Args:
        cmd: 程序和参数组成的序列，或需要由 Shell 解释的可信命令字符串。

    Returns:
        标准输出和错误流的合并文本，超时返回 False。程序以非零状态退出时仍返回文本。

    Raises:
        OSError: 无法启动指定的程序。
    """
    if sys.platform == "win32":
        目录 = _工具目录()
        for 路径 in (
            Path("C:/efun_view_system/resources/cmdrt.exe"),
            目录.parent / "resources" / "cmdrt.exe",
            目录 / "cmdrt.exe",
            目录.parent / "cmdrt.exe",
        ):
            if 路径.is_file():
                cmd = f'"{路径}" {cmd}' if isinstance(cmd, str) else [str(路径), *cmd]
                break
    return 运行命令(cmd, timeout=5)


def 编译_nuitka(文件路径: _路径, 编译目录: _路径, 编译器目录: _路径) -> None | Literal[False]:
    """用 Nuitka 的独立目录模式编译脚本，最多等待 20 分钟。

    需要 Nuitka 和可用的 C 编译器。脚本引用 PyEfun 时，请先在编译环境中安装本包。

    Args:
        文件路径: 可信的 Python 入口脚本路径。编译时以脚本父目录为工作目录。
        编译目录: 存放编译中间文件和独立分发目录的输出位置。
        编译器目录: 优先查找 C 编译器的目录，会添加到子进程 PATH 的开头。Windows 上传空串会使用默认配置。

    Returns:
        成功返回 None。命令以非零状态退出或超时时返回 False。

    Raises:
        OSError: 无法启动解释器或脚本所在目录不可用。
    """
    脚本 = Path(文件路径).resolve()
    参数 = [取python执行路径(), "-m", "nuitka", "--standalone", "--show-memory", "--show-progress"]
    参数.extend(_发行元数据参数("--include-distribution-metadata"))
    if sys.platform == "win32":
        参数.append("--mingw64")
    参数.extend([f"--output-dir={Path(编译目录).resolve()}", str(脚本)])
    if _执行(参数, True, 编译器目录, timeout=1200, cwd=脚本.parent, 检查退出码=True) is False:
        return False
    return None


def 自动处理依赖缺失问题(文件运行路径: _路径, 文件运行目录: _路径) -> bool:
    """运行可信产物一次，根据其缺失模块提示复制本地依赖。

    Args:
        文件运行路径: 已编译的可信程序。
        文件运行目录: 已存在的独立分发目录。

    Returns:
        新复制一个模块或包时返回 True。超时、未定位到模块或目标已存在时返回 False。
    """
    global 上一次依赖
    结果 = cmd回显模式([str(Path(文件运行路径).resolve())])
    if not 结果:
        return False
    匹配 = re.search(r"(?:No module named|AttributeError: module) '([\w.]+)'", 结果)
    if not 匹配 or not all(部分.isidentifier() for 部分 in 匹配[1].split(".")):
        return False
    模块 = 匹配[1].split(".")[0]
    文件 = 定位模块所在路径(模块)
    if not 文件:
        日志.输出(f"未找到依赖 {模块}，请检查当前 Python 环境")
        return False
    源 = Path(文件)
    if 源.name == "__init__.py":
        源 = 源.parent
    目标 = Path(文件运行目录) / 源.name
    if 目标.exists() or 目标.is_symlink() or 源.is_symlink():
        return False
    try:
        if 源.is_dir():
            if 目标.resolve().is_relative_to(源.resolve()):
                return False
            shutil.copytree(源, 目标, symlinks=True)
        elif 源.is_file():
            with 源.open("rb") as 输入, 目标.open("xb") as 输出:
                shutil.copyfileobj(输入, 输出)
        else:
            return False
    except OSError as 错误:
        日志.输出(f"复制依赖失败 {错误}")
        return False
    上一次依赖 = str(源)
    return True


def 编译文件(
    文件路径: _路径,
    编译目录: _路径 = "",
    编译器目录: _路径 = "",
    不编译: bool = False,
    不寻找依赖: bool = False,
) -> None:
    """调用 Nuitka，按需复制资源并运行可信产物检查依赖。

    Args:
        文件路径: 可信脚本路径。
        编译目录: 输出目录，默认是脚本旁的 o 目录。
        编译器目录: 编译器可执行程序所在目录。
        不编译: 为 True 时只处理已有产物。
        不寻找依赖: 为 True 时不复制资源也不运行产物。默认可能多次执行产物。

    Returns:
        不返回编译状态。请检查日志与产物，依赖检查最多会运行产物 32 次。
    """
    脚本 = Path(路径优化(文件路径)).resolve()
    输出 = Path(编译目录).resolve() if 编译目录 else 脚本.parent / "o"
    工具 = 编译器目录 or (编译器配置.默认编译器路径 if sys.platform == "win32" else "")
    if not 不编译 and 编译_nuitka(脚本, 输出, 工具) is False:
        return
    if 不寻找依赖:
        return
    分发 = 输出 / f"{脚本.stem}.dist"
    程序 = 分发 / (脚本.stem + (".exe" if sys.platform == "win32" else ".bin"))
    if not 程序.is_file() or 程序.is_symlink() or 分发.is_symlink():
        日志.输出(f"未找到可用的编译产物 {程序}")
        return
    资源 = 脚本.parent / "resources"
    if 资源.is_dir() and not (分发 / "resources").exists():
        shutil.copytree(资源, 分发 / "resources", symlinks=True)
    for _ in range(32):
        if not 自动处理依赖缺失问题(程序, 分发):
            return
    日志.输出("已达到依赖检查次数上限，请手动检查剩余依赖")


def 初始化编译环境() -> bool:
    """检查 GCC 和 Nuitka，Windows 可复用旧版工具包内已准备的本地归档。

    仅使用用户已确认可信的本地工具和归档。缺失时提示手动安装，不下载文件或调用 pip。

    Returns:
        GCC 和 Nuitka 均可用时返回 True，缺少工具或本地解压失败时返回 False。
    """
    目录 = _工具目录()
    if sys.platform == "win32" and 目录.is_dir():
        from pyefun.编码解码.zip解压缩 import zip解压

        本地 = os.environ.get("LOCALAPPDATA")
        if 本地:
            缓存 = Path(本地) / "Nuitka" / "Nuitka"
            for 文件名, 子路径 in (
                ("ccache-3.7.12-windows-32.zip", "ccache"),
                ("depends22_x64.zip", "depends/x86_64"),
            ):
                归档 = 目录 / 文件名
                目标 = 缓存 / 子路径
                if 归档.is_file() and not 目标.exists() and zip解压(str(归档), str(目标)) is False:
                    return False
        if (
            取gcc版本() == "没有找到gcc"
            and (目录 / "mingw64.7z").is_file()
            and not (目录 / "mingw64").exists()
        ):
            try:
                解压7z(目录 / "mingw64.7z", 目录)
            except OSError as 错误:
                日志.输出(f"解压编译工具失败 {错误}")
                return False
    if 取gcc版本() == "没有找到gcc":
        日志.输出("请安装 GCC 并检查编译器目录或 PATH")
        return False
    if 取nuitka版本() == "没有找到nuitka":
        日志.输出("请在编译用的 Python 环境中安装 Nuitka")
        return False
    return True
