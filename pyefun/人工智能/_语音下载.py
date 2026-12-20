"""按固定清单从安装包取出模型。下载和解包都在缓存目录内暂存，完成后一次更名。"""

import errno
import hashlib
import json
import os
import shutil
import tarfile
from collections.abc import Callable, Generator
from contextlib import closing
from functools import cache
from http.client import HTTPException
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import TYPE_CHECKING
from urllib import request
from urllib.error import URLError
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from ._语音模型 import _模型包

_清单 = ".pyefun.json"


@cache
def _下载锁(目录名: str):
    # 只按内置模型分配锁。不同模型可以同时下载。
    return Lock()


def _摘要(文件: Path) -> str:
    with 文件.open("rb") as 流:
        return hashlib.file_digest(流, "sha256").hexdigest()


def _检查本地(目录: Path, 配置: "_模型包") -> None:
    for 名称 in 配置.文件:
        文件 = 目录 / 名称
        if not 文件.is_file() or not 文件.stat().st_size:
            raise FileNotFoundError(f"缺少本地模型文件 {文件}，请先下载 {配置.目录名}")
    # 手工部署的模型没有清单，沿用原来的加载方式。
    清单 = 目录 / _清单
    if 清单.is_file():
        try:
            记录 = json.loads(清单.read_text("utf-8"))
        except ValueError:
            记录 = None
        if not isinstance(记录, dict) or any(
            记录.get(名称) != _摘要(目录 / 名称) for 名称 in 配置.文件
        ):
            raise OSError(f"本地模型校验失败，请移走 {目录} 后重新下载")


def _下载地址(配置: "_模型包") -> str:
    地址 = 配置.下载地址
    if 镜像 := os.environ.get("PYEFUN_ASR_BASE_URL"):
        地址段 = urlsplit(镜像)
        if (
            地址段.scheme != "https"
            or not 地址段.hostname
            or 地址段.username is not None
            or 地址段.query
            or 地址段.fragment
        ):
            raise ValueError("PYEFUN_ASR_BASE_URL 须为不带凭据和查询参数的 HTTPS 目录地址")
        地址 = f"{镜像.rstrip('/')}/{配置.目录名}.tar.bz2"
    return 地址


def _下载块(配置: "_模型包") -> Generator[tuple[int, bytes], None, None]:
    """返回每块的起始偏移和数据。收到部分内容后断网时，最多续传一次。"""
    地址 = _下载地址(配置)
    总量 = 配置.字节数
    已收 = 0
    for 次数 in range(2):
        请求 = request.Request(地址, headers={"Range": f"bytes={已收}-"}) if 已收 else 地址
        try:
            with request.urlopen(请求, timeout=120) as 响应:
                if urlsplit(响应.geturl()).scheme != "https":
                    raise OSError("模型下载需要 HTTPS 响应")
                if 响应.status == 200:
                    已收 = 0  # 镜像忽略 Range 时从头接收，避免将完整包拼到残包后面。
                elif 已收 and 响应.status == 206:
                    if 响应.headers.get("Content-Range") != f"bytes {已收}-{总量 - 1}/{总量}":
                        raise OSError("模型续传的字节范围不匹配")
                else:
                    raise OSError("模型下载响应状态异常")
                while 数据 := 响应.read(1024**2):
                    if 已收 + len(数据) > 总量:
                        raise OSError("模型包超过预期大小")
                    yield 已收, 数据
                    已收 += len(数据)
                if 已收 == 总量:
                    return
                if not 已收:
                    break
        except (URLError, TimeoutError, ConnectionError, HTTPException) as 错误:
            if 次数 or not 0 < 已收 < 总量:
                raise OSError(
                    f"下载 {配置.目录名} 失败，可重试或手动解压 {配置.下载地址}"
                ) from 错误
    raise OSError(f"{配置.目录名} 下载不完整，请检查网络后重试")


def _下载包(配置: "_模型包", 压缩包: Path, 进度回调: Callable[[int, int], None] | None) -> None:
    摘要 = hashlib.sha256()
    已通知 = 0
    with 压缩包.open("xb") as 输出, closing(_下载块(配置)) as 分块:
        for 起点, 数据 in 分块:
            if 起点 == 0 and 输出.tell():
                输出.seek(0)
                摘要 = hashlib.sha256()
            输出.write(数据)
            摘要.update(数据)
            if 进度回调 is not None and 输出.tell() > 已通知:
                已通知 = 输出.tell()
                进度回调(已通知, 配置.字节数)
    if 摘要.hexdigest() != 配置.摘要:
        raise OSError(f"{配置.目录名} 下载大小或 SHA-256 校验失败")


def _解包(配置: "_模型包", 压缩包: Path, 目录: Path) -> None:
    # 仅用清单中的固定相对路径创建文件，包里的脚本、链接和任意路径均不能写出。
    需要 = {f"{配置.目录名}/{名称}": 名称 for 名称 in 配置.文件}
    记录 = {}
    已解压 = 0
    with tarfile.open(压缩包, "r|bz2") as 包:
        for 项 in 包:
            名称 = 需要.get(项.name)
            if 名称 is None:
                continue
            if not 项.isfile() or 项.size <= 0 or 名称 in 记录:
                raise OSError(f"模型包中的文件无效或重复 {名称}")
            已解压 += 项.size
            if 已解压 > 配置.解压字节数:
                raise OSError("模型解压后超过预期大小")
            文件 = 目录 / 名称
            文件.parent.mkdir(parents=True, exist_ok=True)
            源 = 包.extractfile(项)
            if 源 is None:
                raise OSError(f"无法解压模型文件 {名称}")
            with 源, 文件.open("xb") as 输出:
                shutil.copyfileobj(源, 输出, length=1024**2)
            记录[名称] = _摘要(文件)
    if len(记录) != len(需要):
        raise OSError("下载的模型包缺少必需文件")
    if 已解压 != 配置.解压字节数:
        raise OSError("模型解压后大小与清单不符")
    (目录 / _清单).write_text(json.dumps(记录), encoding="utf-8")


def _安装(
    配置: "_模型包",
    目标: Path,
    进度回调: Callable[[int, int], None] | None = None,
) -> Path:
    with _下载锁(配置.目录名):
        if 目标.exists() or 目标.is_symlink():
            _检查本地(目标, 配置)
            return 目标
        目标.parent.mkdir(parents=True, exist_ok=True)
        # 安装时压缩包与推理文件同时存在，完成后只保留后者和校验清单。
        所需 = 配置.字节数 + 配置.解压字节数
        可用 = shutil.disk_usage(目标.parent).free
        if 可用 < 所需:
            raise OSError(
                errno.ENOSPC,
                f"模型缓存空间不足，安装至少需 {ceil(所需 / 2**20)} MiB，"
                f"当前可用 {可用 // 2**20} MiB。可指定其他模型目录或设置 PYEFUN_ASR_CACHE",
                目标.parent,
            )
        with TemporaryDirectory(dir=目标.parent, prefix=".pyefun-") as 临时:
            压缩包 = Path(临时) / "model.tar.bz2"
            目录 = Path(临时) / "model"
            _下载包(配置, 压缩包, 进度回调)
            _解包(配置, 压缩包, 目录)
            try:
                目录.rename(目标)
            except OSError:
                # 其他进程可能已先完成安装。只使用完整的结果。
                if not 目标.is_dir():
                    raise
                _检查本地(目标, 配置)
        return 目标
