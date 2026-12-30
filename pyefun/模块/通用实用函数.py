"""通过 ubelt 提供字典、路径、缓存和控制台工具。需安装 `pyefun[tools]` 或单独安装 ubelt。"""

from __future__ import annotations

import operator
import os
from collections import OrderedDict
from collections.abc import Callable, Iterable, Iterator
from tempfile import TemporaryDirectory
from threading import Thread
from types import ModuleType
from typing import Any

import ubelt as ub


def 取sha1(data: Any, 哈希算法: str = "sha1") -> str:
    """返回数据的十六进制摘要，与取哈希共用默认 SHA-1 算法。

    Args:
        data: 要计算摘要的内容，如文本、字节、列表或字典。
        哈希算法: 摘要算法名，如 `sha1` 或 `sha256`。
    """
    return 取哈希(data, 哈希算法)


def 取哈希(data: Any, 哈希算法: str = "sha1") -> str:
    """使用 ubelt 对对象内容计算摘要，适合确定缓存键。

    Args:
        data: 要计算摘要的内容，如文本、字节、列表或字典。
        哈希算法: 摘要算法名，如 `sha1` 或 `sha256`。
    """
    return ub.hash_data(data, hasher=哈希算法)


def 取文件哈希(文件路径: str, 哈希算法: str = "sha1") -> str:
    """按指定算法计算整个文件的十六进制摘要。

    Args:
        文件路径: 指向可读文件的完整路径或相对路径。
        哈希算法: 摘要算法名，如 `sha1` 或 `sha256`。

    Raises:
        FileNotFoundError: 指定文件不存在。
    """
    return ub.hash_file(文件路径, hasher=哈希算法, base="hex")


def 运行命令(
    str: str | list[str],
    运行目录: str | None = None,
    环境变量: dict[str, str] | None = None,
    显示信息: int | None = 0,
    后台运行: bool = False,
    shell: bool = False,
) -> str | None:
    """运行可信命令。前台读取标准输出，后台启动后立即返回。

    Args:
        str: 命令文本或参数列表。用列表时，第一项是程序，其余每项是一个参数。
        运行目录: 子进程的工作目录，省略时沿用当前目录。
        环境变量: 子进程使用的完整环境。省略时继承当前进程的环境。
        显示信息: ubelt 的输出详细程度。设为 0 时不回显执行信息。
        后台运行: 设为 True 时不等待命令结束，也不收集子进程的输出。
        shell: 是否交给系统 shell 解释。仅在命令和参数均可信时开启。

    Returns:
        前台返回标准输出文本，后台成功启动后返回 None。启动成功不保证命令最终执行成功。

    Raises:
        OSError: 无法启动子进程，例如指定的程序不存在。
    """
    info = ub.cmd(
        str,
        cwd=运行目录,
        env=环境变量,
        verbose=显示信息,
        detach=后台运行,
        capture=not 后台运行,
        shell=shell,
    )
    if 后台运行:
        Thread(target=info["proc"].wait, daemon=True).start()
        return None
    return info["out"]


def 取缓存目录(name: str) -> str:
    """创建并返回应用缓存目录，将用户目录缩写为 ~。

    Args:
        name: 用作缓存子目录名的应用标识。
    """
    return ub.shrinkuser(系统_设置应用缓存目录(name))


def 下载文件(url: str, 保存文件路径: str | None = None) -> str:
    """下载到本地并返回缩写路径，网络异常向上传播。

    Args:
        url: 要访问的文件地址，调用时可能发起网络请求。
        保存文件路径: 本地目标文件路径。省略时由 ubelt 选择目录并从网址取名。
    """
    fpath = ub.download(url, fpath=保存文件路径, verbose=0)
    return ub.shrinkuser(fpath)


def 下载文件缓存(url: str, 保存文件路径: str | None = None) -> str:
    """优先使用已有下载缓存，返回缩写路径。

    Args:
        url: 要访问的文件地址，调用时可能发起网络请求。
        保存文件路径: 本地目标文件路径。省略时由 ubelt 选择目录并从网址取名。
    """
    fpath = ub.grabdata(url, fpath=保存文件路径, verbose=0)
    return ub.shrinkuser(fpath)


def 字典_取最小值(indexable: Any, key: Any = None) -> Any:
    """返回最小值对应的键或索引，可用 key 转换比较值。

    Args:
        indexable: 待比较的非空序列或字典。对字典按值比较，返回键。
        key: 从每个值提取比较依据的函数。省略时直接比较原值。
    """
    return ub.argmin(indexable, key)


def 字典_分组(数组: Any, 类别数组: Iterable | Callable) -> dict:
    """按类别序列或函数分类，保留各组成员的原顺序。

    Args:
        数组: 逐项分到各组的原始数据。
        类别数组: 与数据一一对应的类别，或接收单项并返回分组键的函数。

    Examples:
        # 本例使用 ubelt，可通过 pyefun[tools] 安装。
        from pyefun.模块.通用实用函数 import 字典_分组

        商品 = ["铅笔", "苹果", "橡皮"]
        分组 = 字典_分组(商品, ["文具", "水果", "文具"])
        assert 分组["文具"] == ["铅笔", "橡皮"]
    """
    return ub.group_items(数组, 类别数组)


def 字典_统计(
    数组: Any,
    weights: Iterable | None = None,
    ordered: bool = False,
    labels: Iterable | None = None,
) -> dict:
    """统计各项次数，传入 weights 时改为累计权重。

    Args:
        数组: 每项都能用作字典键的待统计数据。
        weights: 每项对应的权重。省略时每次加 1，长度不等时只统计双方能配对的部分。
        ordered: 是否按累计值从小到大排列结果。
        labels: 预置的所有类别，未出现的类别计为 0。

    Raises:
        KeyError: 提供了 labels，但输入中有类别未列入 labels。
    """
    return ub.dict_hist(数组, weights, ordered, labels)


def 字典_取子集(
    数组: Any, key: Any, default: Any = ub.util_const.NoParam, cls: type = OrderedDict
) -> dict:
    """按给定键顺序建立子集，未给默认值且键缺失时抛出 KeyError。

    Args:
        数组: 按键查找数据的原字典。
        key: 要保留的键序列，顺序决定输出顺序。
        default: 缺失键的替代值。显式传入 None 时保留该键并填入 None。
        cls: 用于创建结果的字典类型，默认为 OrderedDict。

    Raises:
        KeyError: 目标键不存在且没有指定 default。
    """
    return ub.dict_subset(数组, key, default, cls)


def 字典_取值(字典: dict, key: Any, default: Any = None) -> list:
    """按键的排列顺序取值，缺失的键用 default 补齐。

    Args:
        字典: 按键读取的原字典。
        key: 按期望输出顺序排列的键序列，可包含重复键。
        default: 键不存在时填入列表的值。
    """
    return [字典.get(k, default) for k in key]


def 字典_合并(*args: Any) -> dict:
    """从左至右合并字典，后面的值覆盖同名键。

    Args:
        args: 按优先级由低到高传入的多个字典。
    """
    return ub.dict_union(*args)


def 字典_差集(*args: Any) -> dict:
    """返回首个字典中其余参数都未包含的键值对。

    Args:
        args: 第一个参数是原字典，其后可传要排除的字典或键序列。
    """
    return ub.dict_diff(*args)


def 字典_根据值重建(func: Any, dict_: Any) -> dict:
    """对各值应用映射并保留原键。

    Args:
        func: 接收旧值并返回新值的函数，或以旧值为键的映射。
        dict_: 保留其全部键、逐项转换值的原字典。
    """
    return ub.map_vals(func, dict_)


def 字典_根据健重建(func: Any, dict_: Any) -> dict:
    """根据映射重建键。保留旧名中的“健”以兼容已有代码。

    Args:
        func: 接收旧键并返回新键的函数或映射。两个键映射到同一新键时会报错。
        dict_: 保留其全部值、逐项转换键的原字典。
    """
    return ub.map_keys(func, dict_)


def 字典_根据值排序(dict_: Any, key: Any = None, reverse: bool = False) -> dict:
    """根据值排序，reverse 为真时降序。

    Args:
        dict_: 要排序的原字典，结果保存在新字典中。
        key: 接收一个值并返回排序依据的函数。省略时直接比较值。
        reverse: 设为 True 时从大到小排列。
    """
    return ub.sorted_vals(dict_, key, reverse)


def 字典_根据键排序(dict_: Any, key: Any = None, reverse: bool = False) -> dict:
    """根据键排序，reverse 为真时降序。

    Args:
        dict_: 要排序的原字典，结果保存在新字典中。
        key: 接收一个键并返回排序依据的函数。省略时直接比较键。
        reverse: 设为 True 时从大到小排列。
    """
    return ub.sorted_keys(dict_, key, reverse)


def 字典_交换健值(dict_: Any, 唯一值: bool = True) -> dict:
    """反转键值。唯一值为假时将相同值对应的键归为一组。

    Args:
        dict_: 所有值都可以作为键的字典。
        唯一值: 为 True 时同值只保留最后一个键，为 False 时保留所有对应键的集合。
    """
    return ub.invert_dict(dict_, unique_vals=唯一值)


def 字典_查找重复项(items: Any, 至少出现: int = 2, key: Any = None) -> dict:
    """返回出现次数达到下限的值及其从零开始的索引列表。

    Args:
        items: 用于查重的原始数据，按遍历顺序编号。
        至少出现: 保留的最少出现次数，计入第一次出现。
        key: 从每项提取分组键的函数。传入后结果用分组键作为字典键。
    """
    return ub.find_duplicates(items, k=至少出现, key=key)


def 灵活字典() -> ub.AutoDict:
    """创建读取缺失键时自动生成子字典的容器。"""
    return ub.AutoDict()


def 灵活有序字典() -> ub.AutoDict:
    """创建按插入顺序迭代的自动嵌套字典。"""
    return ub.AutoOrderedDict()


def 数组_合并为字典(items1: Any, items2: Any, cls: type = dict) -> dict:
    """将键和值配对生成字典，单个值可广播到所有键。

    Args:
        items1: 按顺序提供字典键的序列。
        items2: 与键等长的值序列，或仅含一项的序列，如 `[0]`。
        cls: 接收键值对序列并构造结果的字典类型。

    Raises:
        ValueError: 值序列长度既不等于键数，也不等于 1。
    """
    return ub.dzip(items1, items2, cls)


def 导入包_从路径(路径: str) -> ModuleType:
    """从可信文件路径导入并执行 Python 模块。

    Args:
        路径: 可信 Python 模块文件或包的路径。导入时会执行其中的顶层代码。
    """
    return ub.import_module_from_path(路径)


def 创建连接(文件路径: str, 目标路径: str, 覆盖: bool = False, 显示信息: int | None = 0) -> str:
    """在目标路径创建指向文件路径的符号链接，覆盖需显式开启。

    Args:
        文件路径: 符号链接应指向的原始文件或目录。
        目标路径: 新链接要占用的路径。
        覆盖: 目标位置已有链接时，是否允许替换。
        显示信息: 创建链接时的日志详细程度，0 表示静默。
    """
    return ub.symlink(文件路径, 目标路径, 覆盖, 显示信息)


def 数组_查找重复项(items: Any, 至少出现: int = 2) -> dict:
    """返回重复值及其所有出现位置，索引从零开始。

    Args:
        items: 用于查重的原始数据，按遍历顺序编号。
        至少出现: 保留的最少出现次数，计入第一次出现。

    Examples:
        # 本例使用 ubelt，可通过 pyefun[tools] 安装。
        from pyefun.模块.通用实用函数 import 数组_查找重复项

        订单号 = ["A01", "B02", "A01", "A01", "B02"]
        assert 数组_查找重复项(订单号, 至少出现=3) == {"A01": [0, 2, 3]}
    """
    return 字典_查找重复项(items, 至少出现)


def 命令行_获取参数(
    参数名: str | tuple[str, ...], 默认值: Any = ub.util_const.NoParam, argv: Iterable | None = None
) -> Any:
    """从 argv 或当前命令行读取参数值，缺失时使用默认值。

    Args:
        参数名: 选项名或同一选项的多个名称，如 `('-o', '--output')`。
        默认值: 选项缺失或没有可读值时的返回值。省略时返回 ubelt 的 NoParam 标记。
        argv: 按参数拆分的命令行，如 `['--size', '20']`。省略时读取 `sys.argv`。

    Returns:
        首个匹配选项后面的文本，支持 `--size 20` 和 `--size=20`。数值需自行转换。
    """
    return ub.argval(参数名, 默认值, argv)


def 命令行_是否存在参数(参数名: str | tuple[str, ...], argv: Iterable | None = None) -> bool:
    """判断命令行中是否出现给定标记。

    Args:
        参数名: 选项名或同一选项的多个名称，如 `('-o', '--output')`。
        argv: 命令行参数序列。省略时读取 `sys.argv`，每个标记按整项匹配。
    """
    return ub.argflag(参数名, argv)


def 内存缓存(func: Any) -> Callable:
    """缓存函数调用结果，参数相同时复用。

    Args:
        func: 要缓存的函数，适合相同输入产生相同结果的计算。
    """
    return ub.memoize(func)


def 内存缓存方法(func: Any) -> Callable:
    """为每个实例分别缓存方法结果。

    Args:
        func: 要缓存的实例方法。不同实例各自保存调用结果。
    """
    return ub.memoize_method(func)


def 内存缓存属性(func: Any) -> property:
    """将方法包装为只在首次访问时计算的属性。

    Args:
        func: 除 self 外无需传参的实例方法，计算结果保存在当前实例中。
    """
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
    """根据前后缀、名称和扩展名构造新路径，不修改磁盘。

    Args:
        路径: 用来提取目录、文件名和扩展名的路径。
        末尾: 加在主文件名之后、扩展名之前的文本。
        前缀: 加在主文件名之前的文本。
        扩展名: 包含点号的新扩展名，如 `.png`。传空字符串可移除扩展名。
        名称: 替代原主文件名的文本，无需附加扩展名。
        dpath: 替换原目录的路径。省略时保留原目录。
        relative: ubelt 1.4 尚未实现此选项，请保留 None。
        不包含点: 为 True 时从第一个点分离扩展名，如保留完整的 `.tar.gz`。否则只分离最后一段。

    Raises:
        NotImplementedError: 在 ubelt 1.4 中给 relative 传入了非 None 值。

    Examples:
        # 本例使用 ubelt，可通过 pyefun[tools] 安装。
        from pyefun.模块.通用实用函数 import 路径_名字处理

        新名称 = 路径_名字处理("数据.tar.gz", 末尾="_备份", 不包含点=True)
        assert 新名称 == "数据_备份.tar.gz"
    """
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
    """返回指定用户或当前用户的主目录。

    Args:
        用户名: 本地系统的用户名。省略时查询当前用户。
    """
    return ub.userhome(用户名)


def 路径_替换为用户路径(path: str, home: str = "~") -> str:
    """将主目录前缀替换为 home 标记。

    Args:
        path: 可能以当前用户主目录开头的路径。
        home: 用来替代主目录前缀的文本。
    """
    return ub.shrinkuser(path, home)


def 路径_展开路径(path: str) -> str:
    """展开环境变量和用户目录，再规范路径。

    Args:
        path: 可能包含 `~` 或环境变量的路径文本。
    """
    return 路径_优化路径(ub.expandpath(path))


def 路径_优化路径(path: str) -> str:
    """按当前系统规范化混合斜杠和相对路径段。

    Args:
        path: 包含斜杠、反斜杠、`.` 或 `..` 的路径，无需实际存在。
    """
    return os.path.normpath(os.fspath(path).replace("\\", "/"))


def 路径_合并(*path: str) -> str:
    """依次拼接路径段并规范分隔符。

    Args:
        path: 依次传入至少一个路径段。拼接遵循当前平台的 `os.path.join` 规则。
    """
    return 路径_优化路径(os.path.join(*path))


def 路径_拼接(*path: str) -> str:
    """路径_合并的兼容入口。

    Args:
        path: 依次传入至少一个路径段。拼接遵循当前平台的 `os.path.join` 规则。
    """
    return 路径_合并(*path)


def 路径_分割dir_basename(path: str) -> tuple[str, str]:
    """分离目录和末尾名称。

    Args:
        path: 按当前平台路径规则拆分的文件或目录路径。

    Returns:
        目录和末段名称组成的二元组。以分隔符结尾时，末段名称为空。
    """
    return os.path.split(path)


def 路径_获取目录路径(path: str) -> str:
    """返回路径的目录部分。

    Args:
        path: 需要去掉末段名称的路径。只有文件名时返回空字符串。
    """
    return os.path.dirname(path)


def 路径_获取文件名(path: str) -> str:
    """返回路径最后一项，保留扩展名。

    Args:
        path: 要提取末段名称的路径。以路径分隔符结尾时返回空字符串。
    """
    return os.path.basename(path)


def 目录_创建(
    路径: str | os.PathLike, 权限: int = 1023, 显示信息: int | None = None, 重建: bool = False
) -> str | os.PathLike:
    """递归创建目录。重建为真时会删除已有内容。

    Args:
        路径: 要创建的目录，可包含尚不存在的父目录。
        权限: 传给系统的目录权限位，如 `0o755`，实际权限还受系统设置影响。
        显示信息: ubelt 的日志详细程度。0 表示静默。
        重建: 设为 True 会先删除原目录及其中的所有内容，再重新创建。
    """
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
        """离开上下文时清理临时目录，异常继续向外传播。

        Args:
            异常: 由 with 传入的异常类型、异常对象和回溯信息，正常退出时均为 None。
        """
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
    """创建应用数据子目录并返回路径。

    Args:
        appname: 平台目录下用于区分应用的名称。
        args: 依次追加到应用名之后的子目录名，可省略。
    """
    return str(ub.Path.appdir(appname, *args, type="data").ensuredir())


def 系统_取应用配置目录(appname: str, *args: Any) -> str:
    """返回应用配置子目录路径。

    Args:
        appname: 平台目录下用于区分应用的名称。
        args: 依次追加到应用名之后的子目录名，可省略。
    """
    return str(ub.Path.appdir(appname, *args, type="config"))


def 系统_设置应用配置目录(appname: str, *args: Any) -> str:
    """创建应用配置子目录并返回路径。

    Args:
        appname: 平台目录下用于区分应用的名称。
        args: 依次追加到应用名之后的子目录名，可省略。
    """
    return str(ub.Path.appdir(appname, *args, type="config").ensuredir())


def 系统_取应用缓存目录(appname: str, *args: Any) -> str:
    """返回应用缓存子目录路径。

    Args:
        appname: 平台目录下用于区分应用的名称。
        args: 依次追加到应用名之后的子目录名，可省略。
    """
    return str(ub.Path.appdir(appname, *args, type="cache"))


def 系统_设置应用缓存目录(appname: str, *args: Any) -> str:
    """创建应用缓存子目录并返回路径。

    Args:
        appname: 平台目录下用于区分应用的名称。
        args: 依次追加到应用名之后的子目录名，可省略。
    """
    return str(ub.Path.appdir(appname, *args, type="cache").ensuredir())


def 查找可执行文件(
    名称: str, 匹配所有: bool = False, 路径: str | None = None
) -> str | list[str] | None:
    """在给定路径或 PATH 中查找程序，返回首个路径或所有结果。

    Args:
        名称: 要查找的程序名，如 `python`。
        匹配所有: 为 True 时收集所有匹配项。
        路径: 按系统路径分隔符连接的搜索目录，省略时使用 PATH。

    Returns:
        默认返回首个匹配路径，找不到时返回 None。匹配全部时返回列表，找不到时为空列表。
    """
    return ub.find_exe(名称, 匹配所有, 路径)


def 查找文件或目录(名称: str, 路径: str | None = None, 精确: bool = False) -> Iterator[str]:
    """按名称遍历匹配路径，精确为假时支持通配符。

    Args:
        名称: 要找的名称或模式，如 `*.csv`。
        路径: 按系统路径分隔符连接的搜索目录，省略时使用 PATH。
        精确: 设为 True 时只匹配原名，通配符按普通字符处理。
    """
    return ub.find_path(名称, 路径, 精确)


def 文本_缩进(文本: str, 前缀: str = "    ") -> str:
    """为文本的每一行添加前缀。

    Args:
        文本: 需要统一缩进的单行或多行文本。
        前缀: 每行开头要插入的字符串，默认为四个空格。
    """
    return ub.util_str.indent(文本, 前缀)


def 文本_代码块(文本: str) -> str:
    """去掉代码块的公共缩进和首尾空行。

    Args:
        文本: 含公共缩进的多行文本，如函数体中的三引号字符串。
    """
    return ub.util_str.codeblock(文本)


def 文本_段落(文本: str) -> str:
    """把多行文本整理为一行，合并连续空白。

    Args:
        文本: 含换行符或多余空白的原始段落。
    """
    return ub.util_str.paragraph(文本)


def 文本_水平合并(args: Iterable[str], sep: str = "") -> str:
    """按列水平拼接多行文本块。

    Args:
        args: 按从左到右的顺序给出的文本块，每块可以包含多行。
        sep: 相邻两列之间插入的文本。
    """
    return ub.util_str.hzcat(args, sep)


def 文本_转unicode(str: str | bytes) -> str:
    """解码 UTF-8 字节或直接返回文本。

    Args:
        str: 原始字符串或 UTF-8 字节。解码时会移除字节开头的 UTF-8 BOM。

    Raises:
        UnicodeDecodeError: 输入字节无法按 UTF-8 解码。
    """
    return str.decode("utf-8-sig") if isinstance(str, bytes) else str


class 控制台(ub.CaptureStdout):
    """使用上下文或显式开始、停止捕获标准输出。"""

    def __init__(self, 获取内容: bool = True, 是否启用: bool = True) -> None:
        """设置标准输出的捕获方式。进入 with 或调用 `开始()` 后生效。

        Args:
            获取内容: 设为 True 时只捕获输出，设为 False 时同时向原终端输出。
            是否启用: 是否启用标准输出捕获。
        """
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
        """指定每块大小或期望块数，迭代时依次得到各块。

        Args:
            items: 按顺序分组的可迭代对象。
            分块数量: 每块的元素个数，填正整数。与创建块数二选一。
            创建块数: 期望得到的块数，填正整数。与分块数量二选一。
            创建数量: 输入元素总数。按块数划分且输入没有长度信息时需要提供。
            边界模式: 末块不足时，`none` 保留原样，`cycle` 从头补齐，`replicate` 重复末项。`cycle` 需要可反复遍历的输入，传列表即可。

        Raises:
            ValueError: 同时指定或同时省略分块数量和创建块数，或指定创建块数但无法确定输入总数。
        """
        super().__init__(
            items=items, chunksize=分块数量, nchunks=创建块数, total=创建数量, bordermode=边界模式
        )


def 数组_索引取值(items: Any, indices: Iterable, default: Any = ub.util_const.NoParam) -> Iterator:
    """按给定索引惰性取值。

    Args:
        items: 按下标取值的序列或按键取值的字典。
        indices: 需要的下标或键，结果顺序与之相同。
        default: 仅字典等支持 get 的对象可用。缺失键时返回此值。

    Raises:
        IndexError: 迭代结果时访问了越界的序列下标。
        KeyError: 迭代结果时键不存在且未提供默认值。
    """
    return ub.util_list.take(items, indices, default)


def 数组_逻辑取值(items: Any, flags: Iterable) -> Iterator:
    """保留对应标记为真的元素。

    Args:
        items: 逐项接受筛选的原始数据。
        flags: 与数据逐项配对的真假标记。任一输入耗尽后即停止。
    """
    return ub.util_list.compress(items, flags)


def 数组_转平面(items: Any) -> Iterator:
    """展开一层嵌套，返回迭代器。

    Args:
        items: 由若干可迭代对象组成的序列，例如包含多个列表的列表。
    """
    return ub.util_list.flatten(items)


def 数组_去重复(items: Any, key: Any = None) -> Iterator:
    """按首次出现的顺序返回唯一项，可指定比较函数。

    Args:
        items: 按原顺序遍历的待去重数据。
        key: 从每项提取判重依据的函数。省略时用原值判重。
    """
    return ub.util_list.unique(items, key)


def 数组_取唯一值的索引(items: Any, key: Any = None) -> Iterator[int]:
    """返回每个唯一值第一次出现的位置，索引从零开始。

    Args:
        items: 需要定位首次出现位置的原始数据。
        key: 从每项提取判重依据的函数。省略时用原值判重。
    """
    return ub.util_list.argunique(items, key)


def 数组_取唯一值的逻辑值(items: Any, key: Any = None) -> list[bool]:
    """返回各项是否为首次出现的布尔列表。

    Args:
        items: 传入带长度的序列，例如列表。省略 `key` 时还需要支持逆序遍历。
        key: 从每项提取判重依据的函数。省略时用原值判重。
    """
    return ub.util_list.unique_flags(items, key)


def 数组_构建逻辑值列表(indices: Iterable, maxval: int | None = None) -> list[bool]:
    """将索引转换为掩码，maxval 是返回列表长度。

    Args:
        indices: 在结果中标记为 True 的位置，索引从 0 开始。
        maxval: 结果长度。省略时取最大索引加 1，空输入需显式给出长度。

    Raises:
        IndexError: 指定位置超出了结果列表的索引范围。
        ValueError: 输入为空且未提供 maxval。
    """
    return ub.util_list.boolmask(indices, maxval)


def 数组_是否全部相同(iterable: Iterable, eq: Callable = operator.eq) -> bool:
    """判断各项是否相同，空序列返回 True。

    Args:
        iterable: 需要逐项比较的可迭代对象。
        eq: 接收两个元素并判断是否相等的函数。
    """
    return ub.allsame(iterable, eq)


def 数组_排序索引(indexable: Any, key: Any = None, reverse: bool = False) -> list:
    """返回排序后的索引或键，不改变原数据。

    Args:
        indexable: 需要按值排序的序列或字典。
        key: 按值提取排序依据。省略时同值还会比较索引或键。字典键类型不同时，可传 `lambda 值: 值`。
        reverse: 设为 True 时按值从大到小返回对应的索引或键。
    """
    return ub.argsort(indexable, key, reverse)


def 数组_取最小值(indexable: Any, key: Any = None) -> Any:
    """返回最小值首次出现的位置或对应的键。

    Args:
        indexable: 待比较的非空序列或字典。对字典按值比较，返回键。
        key: 从每个值提取比较依据的函数。省略时直接比较原值。
    """
    return 字典_取最小值(indexable, key)


def 数组_弹出(iterable: Iterable) -> Any:
    """读取首项。列表不变，迭代器会消耗一项，空输入引发 StopIteration。

    Args:
        iterable: 要读取首个元素的可迭代对象。

    Raises:
        StopIteration: 输入中没有可读取的元素。
    """
    return ub.peek(iterable)


def cmd禁止快速编辑() -> None:
    """在 Windows 控制台关闭快速编辑，保留回显和整行输入等设置。标准输入已重定向时不修改。"""
    import ctypes
    from ctypes.wintypes import DWORD, HANDLE

    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GetStdHandle.restype = HANDLE
    输入 = HANDLE(kernel32.GetStdHandle(-10))
    模式 = DWORD()
    if kernel32.GetConsoleMode(输入, ctypes.byref(模式)):
        # 修改 QUICK_EDIT_MODE (0x40) 必须同时启用 EXTENDED_FLAGS (0x80)。
        kernel32.SetConsoleMode(输入, (模式.value | 0x80) & ~0x40)
