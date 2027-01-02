"""ZIP 文件和目录归档。使用空的独立目录解压可信文件，避免冲突和资源耗尽。"""

import os
import shutil
import stat
import subprocess
from collections.abc import Sequence
from contextlib import nullcontext
from pathlib import Path, PureWindowsPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from pyefun.核心支持库._安全写入 import _安全覆盖
from pyefun.核心支持库.公用函数 import 异常处理返回类型逻辑型


def _写入(
    归档: ZipFile, 路径: str, 名称: str, 保留空目录: bool, 排除: list[os.stat_result]
) -> None:
    """沿用父条目的归档名。链接只保存目标文本，不读取目标文件。"""
    属性 = os.lstat(路径)
    if stat.S_ISLNK(属性.st_mode):
        信息 = ZipInfo(名称)
        信息.create_system = 3
        信息.external_attr = 属性.st_mode << 16
        归档.writestr(信息, os.fsencode(os.readlink(路径)))
        return
    # Windows 目录联接沿用原来的跟随行为。
    if getattr(属性, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        属性 = os.stat(路径)
    if any(os.path.samestat(属性, 项) for 项 in 排除):
        return
    if stat.S_ISDIR(属性.st_mode):
        if 保留空目录:
            归档.write(路径, 名称)
        for 子项 in sorted(os.listdir(路径), key=Path if os.name == "nt" else None):
            条目名 = f"{名称}/{子项}" if 名称 else 子项
            _写入(归档, os.path.join(路径, 子项), 条目名, 保留空目录, 排除)
    elif stat.S_ISREG(属性.st_mode):
        归档.write(路径, 名称, ZIP_DEFLATED)
    else:
        raise ValueError(f"不支持的归档条目 {路径}")


def _压缩(目标: str, 来源: str, mode: str, 保留空目录: bool) -> bool:
    """在打开输出文件前检查输入，避免把源文件截断。"""
    根 = Path(来源).absolute()
    输出 = Path(目标)
    if not 根.exists() or (输出.exists() and 根.samefile(输出)):
        return False
    with _安全覆盖(目标) if mode == "w" else nullcontext(目标) as 实际:
        with ZipFile(实际, mode=mode) as 归档:
            # 缓存输出和临时目录的状态，按文件身份排除硬链接。
            排除 = [输出.stat()] if 输出.exists() else []
            if mode == "w":
                排除.append(实际.parent.stat())
            _写入(归档, str(根), 根.name, 保留空目录, 排除)
    return True


@异常处理返回类型逻辑型
def zip压缩(保存压缩包的路径: str, 欲压缩文件或者文件夹: str, mode: str = "w") -> bool:
    """把文件或目录打包为 ZIP，归档内保留源文件或目录名。

    Args:
        保存压缩包的路径: 包含压缩包文件名的输出路径，父目录应已存在。
        欲压缩文件或者文件夹: 来源文件或目录。递归归档时不单独保留空目录。
        mode: 用 `w` 完成归档后替换原文件，`a` 原地追加，`x` 仅在目标不存在时创建。

    Returns:
        成功返回 True。源路径不存在、与目标相同或写入失败时返回 False。
    """
    return _压缩(保存压缩包的路径, 欲压缩文件或者文件夹, mode, False)


@异常处理返回类型逻辑型
def zip压缩2(压缩包的路径: str, 待压缩的文件或目录: str) -> bool:
    """覆盖归档并保留空目录和符号链接，失败返回 False。

    Args:
        压缩包的路径: 目标 ZIP 文件路径，已有文件将被覆盖。
        待压缩的文件或目录: 递归打包的源目录或单个源文件。符号链接只保存链接目标文本。
    """
    return _压缩(压缩包的路径, 待压缩的文件或目录, "w", True)


def _目标路径(根: Path, 名称: str) -> Path:
    """拒绝盘符、上级路径和任何现有链接，避免覆盖解压目录外的内容。"""
    相对 = PureWindowsPath(名称)
    if 相对.anchor or not 相对.parts or ".." in 相对.parts or ":" in 名称:
        raise ValueError("无效 ZIP 路径")
    目标 = 根
    for 段 in 相对.parts:
        目标 /= 段
        if 目标.is_symlink() or not 目标.resolve().is_relative_to(根):
            raise ValueError("解压路径跨越链接")
    return 目标


def _解压(路径: str, 目录: str, 前缀: Sequence[str], 恢复属性: bool) -> None:
    """逐项检查路径。普通模式将软链接解压为包含链接目标的文本文件。"""
    根 = Path(目录).resolve()
    with ZipFile(路径) as 归档:
        根.mkdir(parents=True, exist_ok=True)
        目录权限 = []
        for 条目 in 归档.infolist():
            名称 = 条目.filename
            if 恢复属性 and not 条目.flag_bits & 0x800:
                try:
                    名称 = 名称.encode("cp437").decode()
                except UnicodeError:
                    pass  # 非 UTF-8 的旧归档沿用 zipfile 解析出的名称。
            if 前缀 and not 名称.startswith(tuple(前缀)):
                continue
            目标 = _目标路径(根, 名称)
            权限 = 条目.external_attr >> 16
            目标.parent.mkdir(parents=True, exist_ok=True)
            if 条目.is_dir():
                目标.mkdir(exist_ok=True)
                if 恢复属性 and 权限:
                    目录权限.append((目标, 权限 & 0o777))
                continue
            if 恢复属性 and stat.S_ISLNK(权限):
                链接 = os.fsdecode(归档.read(条目))
                if PureWindowsPath(链接).anchor or not (
                    目标.parent / 链接
                ).resolve().is_relative_to(根):
                    raise ValueError("链接指向解压目录之外")
                if 目标.is_file():
                    目标.unlink()
                目标.symlink_to(链接)
                continue
            with 归档.open(条目) as 来源:
                if 目标.is_file():
                    目标.unlink()
                with 目标.open("xb") as 输出:
                    shutil.copyfileobj(来源, 输出)
            if 恢复属性 and 权限:
                目标.chmod(权限 & 0o777)
        for 目录项, 模式 in reversed(目录权限):
            目录项.chmod(模式)


@异常处理返回类型逻辑型
def zip解压(压缩包的路径: str, 解压路径: str) -> None | bool:
    """解压 ZIP 文件，自动创建缺少的目录。

    Args:
        压缩包的路径: 待读取的可信 ZIP 文件路径。
        解压路径: 建议指定独立空目录。同名文件会被覆盖，归档中的符号链接按普通文件写出。

    Returns:
        成功时返回 None，出错返回 False。出错前已解压的文件会保留。
    """
    _解压(压缩包的路径, 解压路径, (), False)


@异常处理返回类型逻辑型
def zip解压2(压缩包的路径: str, 解压目录: str, 允许解压路径前缀: Sequence[str] = ()) -> bool:
    """选择 ZIP 中的指定条目解压，恢复普通权限和目录内软链接。

    Args:
        压缩包的路径: 要解压的可信 ZIP 文件路径。
        解压目录: 解压起点。自动创建缺失的目录，可能覆盖同名文件。
        允许解压路径前缀: 按归档内路径开头匹配，例如 `["资料/"]`，留空则解压所有条目。

    Returns:
        成功返回 True。非法路径或读写错误返回 False，已写入的文件不会回滚。
    """
    _解压(压缩包的路径, 解压目录, 允许解压路径前缀, True)
    return True


def zip解压系统命令(压缩包的路径: str, 解压目录: str) -> None:
    """调用系统的 unzip 工具解压可信归档。

    Args:
        压缩包的路径: 要交给本机 unzip 工具读取的可信 ZIP 文件路径。
        解压目录: 输出目录。同名文件会直接覆盖，建议使用独立空目录。

    Raises:
        FileNotFoundError: 系统中找不到 unzip 命令。
        CalledProcessError: unzip 返回非零退出码。
    """
    subprocess.run(["unzip", "-o", str(Path(压缩包的路径).absolute()), "-d", 解压目录], check=True)
