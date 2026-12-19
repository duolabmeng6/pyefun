"""通过 ubelt 提供字典、路径、缓存和控制台工具。需要可选依赖 ubelt。"""

from __future__ import annotations

import operator
import os
from collections import OrderedDict
from collections.abc import Callable, Iterable, Iterator
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import Any

import ubelt as ub


def 取sha1(data: Any, 哈希算法: str = "sha1") -> str:
    """返回数据的十六进制摘要，与取哈希共用默认 SHA-1 算法。"""
    return 取哈希(data, 哈希算法)


def 取哈希(data: Any, 哈希算法: str = "sha1") -> str:
    """使用 ubelt 对对象内容计算摘要，适合确定缓存键。"""
    return ub.hash_data(data, hasher=哈希算法)


def 取文件哈希(文件路径: str, 哈希算法: str = "sha1") -> str:
    """按指定算法计算整个文件的十六进制摘要。"""
    return ub.hash_file(文件路径, hasher=哈希算法, base="hex")


def 运行命令(
    str: str | list[str],
    运行目录: str | None = None,
    环境变量: dict[str, str] | None = None,
    显示信息: int | None = 0,
    后台运行: bool = False,
    shell: bool = False,
) -> str | None:
    """返回命令的标准输出。后台运行可能返回 None，启用 shell 时仅传入可信命令。"""
    info = ub.cmd(str, cwd=运行目录, env=环境变量, verbose=显示信息, detach=后台运行, shell=shell)
    return info["out"]


def 取缓存目录(name: str) -> str:
    """创建并返回应用缓存目录，将用户目录缩写为 ~。"""
    return ub.shrinkuser(系统_设置应用缓存目录(name))


def 下载文件(url: str, 保存文件路径: str | None = None) -> str:
    """下载到本地并返回缩写路径，网络异常向上传播。"""
    fpath = ub.download(url, fpath=保存文件路径, verbose=0)
    return ub.shrinkuser(fpath)


def 下载文件缓存(url: str, 保存文件路径: str | None = None) -> str:
    """优先使用已有下载缓存，返回缩写路径。"""
    fpath = ub.grabdata(url, fpath=保存文件路径, verbose=0)
    return ub.shrinkuser(fpath)


def 字典_取最小值(indexable: Any, key: Any = None) -> Any:
    """返回最小值对应的键或索引，可用 key 转换比较值。"""
    return ub.argmin(indexable, key)


def 字典_分组(数组: Any, 类别数组: Iterable | Callable) -> dict:
    """按类别序列或函数分类，保留各组成员的原顺序。"""
    groups = ub.group_items(数组, 类别数组)
    return groups


def 字典_统计(
    数组: Any,
    weights: Iterable | None = None,
    ordered: bool = False,
    labels: Iterable | None = None,
) -> dict:
    """统计各项次数，传入 weights 时改为累计权重。"""
    data = ub.dict_hist(数组, weights, ordered, labels)
    return data


def 字典_取子集(
    数组: Any, key: Any, default: Any = ub.util_const.NoParam, cls: type = OrderedDict
) -> dict:
    """按给定键顺序建立子集，未给默认值且键缺失时抛出 KeyError。"""
    data = ub.dict_subset(数组, key, default, cls)
    return data


def 字典_取值(字典: dict, key: Any, default: Any = None) -> list:
    """按键的排列顺序取值，缺失的键用 default 补齐。"""
    return [字典.get(k, default) for k in key]


def 字典_合并(*args: Any) -> dict:
    """从左至右合并字典，后面的值覆盖同名键。"""
    data = ub.dict_union(*args)
    return data


def 字典_差集(*args: Any) -> dict:
    """返回首个字典中其余参数都未包含的键值对。"""
    data = ub.dict_diff(*args)
    return data


def 字典_根据值重建(func: Any, dict_: Any) -> dict:
    """对各值应用映射并保留原键。"""
    data = ub.map_vals(func, dict_)
    return data


def 字典_根据健重建(func: Any, dict_: Any) -> dict:
    """根据映射重建键。保留旧名中的“健”以兼容已有代码。"""
    data = ub.map_keys(func, dict_)
    return data


def 字典_根据值排序(dict_: Any, key: Any = None, reverse: bool = False) -> dict:
    """根据值排序，reverse 为真时降序。"""
    data = ub.sorted_vals(dict_, key, reverse)
    return data


def 字典_根据键排序(dict_: Any, key: Any = None, reverse: bool = False) -> dict:
    """根据键排序，reverse 为真时降序。"""
    data = ub.sorted_keys(dict_, key, reverse)
    return data


def 字典_交换健值(dict_: Any, 唯一值: bool = True) -> dict:
    """反转键值。唯一值为假时将相同值对应的键归为一组。"""
    data = ub.invert_dict(dict_, unique_vals=唯一值)
    return data


def 字典_查找重复项(items: Any, 至少出现: int = 2, key: Any = None) -> dict:
    """返回出现次数达到下限的值及其从零开始的索引列表。"""
    data = ub.find_duplicates(items, 至少出现, key)
    return data


def 灵活字典() -> ub.AutoDict:
    """创建读取缺失键时自动生成子字典的容器。"""
    return ub.AutoDict()


def 灵活有序字典() -> ub.AutoDict:
    """创建按插入顺序迭代的自动嵌套字典。"""
    return ub.AutoOrderedDict()


def 数组_合并为字典(items1: Any, items2: Any, cls: type = dict) -> dict:
    """将键和值配对生成字典，单个值可广播到所有键。"""
    return ub.dzip(items1, items2, cls)


def 导入包_从路径(路径: str) -> ModuleType:
    """从可信文件路径导入并执行 Python 模块。"""
    return ub.import_module_from_path(路径)


def 创建连接(文件路径: str, 目标路径: str, 覆盖: bool = False, 显示信息: int | None = 0) -> str:
    """在目标路径创建指向文件路径的符号链接，覆盖需显式开启。"""
    return ub.symlink(文件路径, 目标路径, 覆盖, 显示信息)


def 数组_查找重复项(items: Any, 至少出现: int = 2) -> dict:
    """返回重复值及其所有出现位置，索引从零开始。"""
    data = ub.find_duplicates(items, k=至少出现)
    return data


def 命令行_获取参数(
    参数名: str | tuple[str, ...], 默认值: Any = ub.util_const.NoParam, argv: Iterable | None = None
) -> Any:
    """从 argv 或当前命令行读取参数值，缺失时使用默认值。"""
    return ub.argval(参数名, 默认值, argv)


def 命令行_是否存在参数(参数名: str | tuple[str, ...], argv: Iterable | None = None) -> bool:
    """判断命令行中是否出现给定标记。"""
    return ub.argflag(参数名, argv)


def 内存缓存(func: Any) -> Callable:
    """缓存函数调用结果，参数相同时复用。"""
    return ub.memoize(func)


def 内存缓存方法(func: Any) -> Callable:
    """为每个实例分别缓存方法结果。"""
    return ub.memoize_method(func)


def 内存缓存属性(func: Any) -> property:
    """将方法包装为只在首次访问时计算的属性。"""
    return ub.memoize_property(func)


def 路径_名字处理(
    路径: str,
    末尾: str = "",
    前缀: str = "",
    扩展名: str | None = None,
    名称: str | None = None,
    dpath: str | None = None,
    relative: str | None = None,
    不包含点: bool = False,
) -> str:
    """根据前后缀、名称和扩展名构造新路径，不修改磁盘。"""
    return ub.augpath(
        路径,
        suffix=末尾,
        prefix=前缀,
        ext=扩展名,
        base=名称,
        dpath=dpath,
        relative=relative,
        multidot=不包含点,
    )


def 路径_取用户目录(用户名: str | None = None) -> str:
    """返回指定用户或当前用户的主目录。"""
    return ub.userhome(用户名)


def 路径_替换为用户路径(path: str, home: str = "~") -> str:
    """将主目录前缀替换为 home 标记。"""
    return ub.shrinkuser(path, home)


def 路径_展开路径(path: str) -> str:
    """展开环境变量和用户目录，再规范路径。"""
    return 路径_优化路径(ub.expandpath(path))


def 路径_优化路径(path: str) -> str:
    """按当前系统规范化混合斜杠和相对路径段。"""
    return os.path.normpath(os.fspath(path).replace("\\", "/"))


def 路径_合并(*path: str) -> str:
    """依次拼接路径段并规范分隔符。"""
    return 路径_优化路径(os.path.join(*path))


def 路径_拼接(*path: str) -> str:
    """路径_合并的兼容入口。"""
    return 路径_合并(*path)


def 路径_分割dir_basename(path: str) -> tuple[str, str]:
    """分离目录和末尾名称。"""
    return os.path.split(path)


def 路径_获取目录路径(path: str) -> str:
    """返回路径的目录部分。"""
    return os.path.dirname(path)


def 路径_获取文件名(path: str) -> str:
    """返回路径最后一项，保留扩展名。"""
    return os.path.basename(path)


def 目录_创建(
    路径: str | os.PathLike, 权限: int = 1023, 显示信息: int | None = None, 重建: bool = False
) -> str | os.PathLike:
    """递归创建目录。重建为真时会删除已有内容。"""
    return ub.ensuredir(路径, 权限, 显示信息, 重建)


class 临时目录:
    """支持上下文管理的临时目录，退出时自动清理。"""

    def __init__(self) -> None:
        self._目录: TemporaryDirectory | None = None
        self.dpath: str | None = None

    def 初始化(self) -> str:
        """按需创建临时目录，重复调用时返回同一路径。"""
        if self._目录 is None:
            self._目录 = TemporaryDirectory()
            self.dpath = self._目录.name
        return self._目录.name

    def 清理(self) -> None:
        """清理临时目录及其内容，可多次调用。"""
        if self._目录 is not None:
            self._目录.cleanup()
            self._目录 = None
            self.dpath = None

    def 取路径(self) -> str | None:
        """未初始化或已清理时返回 None。"""
        return self.dpath

    def start(self) -> 临时目录:
        """初始化目录并返回当前对象，兼容 ubelt.TempDir 协议。"""
        self.初始化()
        return self

    ensure = 初始化
    cleanup = 清理
    __enter__ = start

    def __exit__(self, *异常: object) -> None:
        """离开上下文时清理临时目录，异常继续向外传播。"""
        self.清理()


def 系统_取用户数据目录() -> str:
    """返回当前平台的用户数据根目录。"""
    return ub.platform_data_dir()


def 系统_取配置目录() -> str:
    """返回当前平台的用户配置根目录。"""
    return ub.platform_config_dir()


def 系统_缓存目录() -> str:
    """返回当前平台的用户缓存根目录。"""
    return ub.platform_cache_dir()


def 系统_设置应用数据目录(appname: str, *args: Any) -> str:
    """创建应用数据子目录并返回路径。"""
    return str(ub.Path.appdir(appname, *args, type="data").ensuredir())


def 系统_取应用配置目录(appname: str, *args: Any) -> str:
    """返回应用配置子目录路径。"""
    return str(ub.Path.appdir(appname, *args, type="config"))


def 系统_设置应用配置目录(appname: str, *args: Any) -> str:
    """创建应用配置子目录并返回路径。"""
    return str(ub.Path.appdir(appname, *args, type="config").ensuredir())


def 系统_取应用缓存目录(appname: str, *args: Any) -> str:
    """返回应用缓存子目录路径。"""
    return str(ub.Path.appdir(appname, *args, type="cache"))


def 系统_设置应用缓存目录(appname: str, *args: Any) -> str:
    """创建应用缓存子目录并返回路径。"""
    return str(ub.Path.appdir(appname, *args, type="cache").ensuredir())


def 查找可执行文件(
    名称: str, 匹配所有: bool = False, 路径: str | None = None
) -> str | list[str] | None:
    """在给定路径或 PATH 中查找程序，返回首个路径或所有结果。"""
    return ub.find_exe(名称, 匹配所有, 路径)


def 查找文件或目录(名称: str, 路径: str | None = None, 精确: bool = False) -> Iterator[str]:
    """按名称遍历匹配路径，精确为假时支持通配符。"""
    return ub.find_path(名称, 路径, 精确)


def 文本_缩进(文本: str, 前缀: str = "    ") -> str:
    """为文本的每一行添加前缀。"""
    return ub.util_str.indent(文本, 前缀)


def 文本_代码块(文本: str) -> str:
    """去掉代码块的公共缩进和首尾空行。"""
    return ub.util_str.codeblock(文本)


def 文本_段落(文本: str) -> str:
    """把多行文本整理为一行，合并连续空白。"""
    return ub.util_str.paragraph(文本)


def 文本_水平合并(args: Iterable[str], sep: str = "") -> str:
    """按列水平拼接多行文本块。"""
    return ub.util_str.hzcat(args, sep)


def 文本_转unicode(str: str | bytes) -> str:
    """解码 UTF-8 字节或直接返回文本。"""
    return str.decode("utf-8-sig") if isinstance(str, bytes) else str


class 控制台(ub.CaptureStdout):
    """使用上下文或显式开始、停止捕获标准输出。"""

    def __init__(self, 获取内容: bool = True, 是否启用: bool = True) -> None:
        super().__init__(suppress=获取内容, enabled=是否启用)

    def 停止(self) -> None:
        """保存本次捕获的文本并恢复原来的标准输出。"""
        if self.started:
            try:
                self.text = self.cap_stdout.getvalue()
            finally:
                self.stop()
                self.close()

    def 开始(self) -> None:
        """开始捕获标准输出。"""
        self.start()

    def 获取内容(self) -> str:
        """返回上一次捕获的内容，去掉首尾空白。"""
        return (self.text or "").strip()


class 分块(ub.chunks):
    """将可迭代对象按块大小或块数分组，边界模式支持 none、cycle、replicate。"""

    def __init__(
        self,
        items: Any,
        分块数量: int | None = None,
        创建块数: int | None = None,
        创建数量: int | None = None,
        边界模式: str = "none",
    ) -> None:
        super().__init__(
            items=items, chunksize=分块数量, nchunks=创建块数, total=创建数量, bordermode=边界模式
        )


def 数组_索引取值(items: Any, indices: Iterable, default: Any = ub.util_const.NoParam) -> Iterator:
    """按给定索引惰性取值。"""
    return ub.util_list.take(items, indices, default)


def 数组_逻辑取值(items: Any, flags: Iterable) -> Iterator:
    """保留对应标记为真的元素。"""
    return ub.util_list.compress(items, flags)


def 数组_转平面(items: Any) -> Iterator:
    """展开一层嵌套，返回迭代器。"""
    return ub.util_list.flatten(items)


def 数组_去重复(items: Any, key: Any = None) -> Iterator:
    """按首次出现的顺序返回唯一项，可指定比较函数。"""
    return ub.util_list.unique(items, key)


def 数组_取唯一值的索引(items: Any, key: Any = None) -> Iterator[int]:
    """返回每个唯一值第一次出现的位置，索引从零开始。"""
    return ub.util_list.argunique(items, key)


def 数组_取唯一值的逻辑值(items: Any, key: Any = None) -> list[bool]:
    """返回各项是否为首次出现的布尔列表。"""
    return ub.util_list.unique_flags(items, key)


def 数组_构建逻辑值列表(indices: Iterable, maxval: int | None = None) -> list[bool]:
    """将索引转换为掩码，maxval 是返回列表长度。"""
    return ub.util_list.boolmask(indices, maxval)


def 数组_是否全部相同(iterable: Iterable, eq: Callable = operator.eq) -> bool:
    """判断各项是否相同，空序列返回 True。"""
    return ub.allsame(iterable, eq)


def 数组_排序索引(indexable: Any, key: Any = None, reverse: bool = False) -> list:
    """返回排序后的索引或键，不改变原数据。"""
    return ub.argsort(indexable, key, reverse)


def 数组_取最小值(indexable: Any, key: Any = None) -> Any:
    """返回最小值首次出现的位置或对应的键。"""
    return ub.argmin(indexable, key)


def 数组_弹出(iterable: Iterable) -> Any:
    """读取首项。列表不变，迭代器会消耗一项，空输入引发 StopIteration。"""
    return ub.peek(iterable)


def cmd禁止快速编辑() -> None:
    """在 Windows 控制台禁用快速编辑模式。"""
    import ctypes

    kernel32 = ctypes.windll.kernel32
    kernel32.SetConsoleMode(kernel32.GetStdHandle(-10), 128)
