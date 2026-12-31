"""易函数。可用 import pyefun as ef，也可按用途从子包导入中文函数。"""

from collections.abc import Callable as _Callable
from collections.abc import Iterable as _Iterable
from types import ModuleType as _ModuleType
from typing import TYPE_CHECKING as _检查类型
from typing import Any as _Any


def _按需导出(空间: dict[str, _Any], 来源: _Callable[[], _Iterable[_ModuleType]]):
    """依次查找，命中后不再导入后续模块。读异常级别时取实时值。"""
    公开名 = frozenset(空间["__all__"])

    def 读取(name: str) -> _Any:
        if name in 公开名:
            for 模块 in 来源():
                if name in vars(模块):
                    对象 = getattr(模块, name)
                    if name != "异常显示信息":
                        空间[name] = 对象
                    return 对象
        raise AttributeError(f"模块 {空间['__name__']!r} 没有属性 {name!r}")

    return 读取, lambda: sorted(空间.keys() | 公开名)


from . import 基础, 并发, 数据处理, 文件, 文本, 时间, 系统, 网络  # noqa: E402

# 保留编辑器的签名提示。runpy 返回全局字典，不能按需读取模块属性。
if _检查类型 or __name__ != __package__:
    from .基础 import (  # noqa: F401
        json解析,
        保留位数,
        列表_倒序排列,
        列表_删除指定值,
        列表_加入成员,
        列表_取值并删除,
        列表_取出现次数,
        列表_合并为字典,
        列表_合并列表,
        列表_大小排序,
        列表_插入成员,
        列表_查找成员位置,
        列表_转字典,
        到字节集,
        到数值,
        到整数,
        到文本,
        到时间,
        取整,
        取整数,
        取最大数,
        取最小数,
        取绝对值,
        取随机数,
        向上取整,
        向下取整,
        四舍五入,
        字典_取值并删除,
        字典_取值添加,
        字典_取全部值,
        字典_取全部键,
        字典_取出并删除最后键值,
        字典_取指定键值,
        字典_拷贝,
        字典_清空,
        字典_生成,
        字典_转列表,
        数组,
        数组_取随机成员,
        数组_取随机成员数组,
        数组_按子成员大小排序,
        数组_按成员长度排序,
        求余弦,
        求反正切,
        求平方根,
        求次方,
        求正切,
        求正弦,
        置随机数种子,
    )
    from .并发 import (  # noqa: F401
        事件锁,
        互斥锁,
        信号量,
        取当前线程名称,
        启动线程,
        线程,
        线程_取主线程,
        线程_取当前线程,
        线程_取所有活动对象,
        线程_取活动对象数,
        线程_取线程标识符,
        线程池,
        进程,
        进程池,
        进程队列,
        递归锁,
    )
    from .数据处理 import (  # noqa: F401
        json到文本,
        json加载,
        取环境变量,
        取系统所有环境变量,
        环境变量_从文本中加载至系统,
        环境变量_从文本中解析,
        环境变量_获取,
        环境变量_设置,
        置环境变量,
        配置项,
    )
    from .文件 import (  # noqa: F401
        写到文件,
        创建目录,
        删除文件,
        删除目录,
        取当前目录,
        取文件修改时间,
        取文件创建时间,
        取文件访问时间,
        取资源文件路径,
        取运行目录,
        复制文件,
        复制目录,
        改变当前进程目录,
        改变目录,
        文件_保存,
        文件_修改文件时间,
        文件_修改权限,
        文件_写出,
        文件_删除,
        文件_取扩展名,
        文件_取文件名,
        文件_取文件大小,
        文件_取父目录,
        文件_取目录,
        文件_是否为文件,
        文件_是否为目录,
        文件_是否为绝对路径,
        文件_更名,
        文件_枚举,
        文件_检查权限,
        文件_目录文件列表,
        文件_获取文件信息,
        文件_路径取扩展名,
        文件_追加文本,
        文件_递归获取所有文件,
        文件_遍历子目录,
        文件从列表中选取存在的文件路径,
        文件是否存在,
        文件更名,
        目录_取文件夹大小,
        目录_枚举,
        移动文件,
        读入文件,
        读入文本,
        路径_取目录名,
        路径_合并,
        路径优化,
    )
    from .文本 import (  # noqa: F401
        加密_CRC32,
        加密_MD5,
        加密_SHA,
        加密_SHA3,
        文本_TAB转空格,
        文本_取IP地址,
        文本_取IP跟端口,
        文本_取QQ号码,
        文本_取随机IP,
        正则匹配IP地址,
        正则匹配URL,
        编码_ANSI到USC2,
        编码_BASE64编码,
        编码_BASE64解码,
        编码_GBK编码,
        编码_GBK解码,
        编码_URL编码,
        编码_URL解码,
        编码_USC2到ANSI,
        编码_UTF8编码,
        编码_UTF8解码,
        strCut,
        倒找文本,
        分割文本,
        删全部空,
        删尾空,
        删首尾空,
        删首空,
        判断文本,
        判断文本s,
        到全角,
        到半角,
        到大写,
        到小写,
        加密_HmacSHA256,
        取代码,
        取文本中间,
        取文本右边,
        取文本左边,
        取文本长度,
        取空白文本,
        取重复文本,
        子文本替换,
        字符,
        寻找文本,
        数组_转文本,
        文本_删中间,
        文本_删右边,
        文本_删左边,
        文本_判断文本前缀,
        文本_判断文本后缀,
        文本_单词首字母大写,
        文本_取中间_批量,
        文本_取出中间文本,
        文本_取出文本中汉字,
        文本_取出现次数,
        文本_取双字节字符,
        文本_取右边,
        文本_取左边,
        文本_取手机号码,
        文本_取电话号码,
        文本_取网址,
        文本_取身份证号码,
        文本_取邮政编码,
        文本_取邮箱号码,
        文本_取随机姓氏,
        文本_取随机字母,
        文本_取随机字母和数字,
        文本_取随机手机号,
        文本_取随机数字,
        文本_取随机汉字,
        文本_取随机邮箱,
        文本_填充空格_右对齐,
        文本_填充空格_居中,
        文本_填充空格_左对齐,
        文本_大小写翻转,
        文本_是否为大写字母,
        文本_是否为字母,
        文本_是否为小写字母,
        文本_是否为数字,
        文本_是否为数字字母,
        文本_是否为汉字,
        文本_汉字转拼音,
        文本_自动补零,
        文本_逐字分割,
        文本_颠倒,
        文本区分_只取字母,
        文本区分_只取数字,
        文本编码转换,
        正则,
        正则匹配中文,
        正则匹配密码,
        正则匹配手机号码,
        正则匹配数字,
        正则匹配用户名,
        正则匹配英文,
        正则匹配身份证号码,
        正则匹配邮政编码,
        正则匹配邮箱,
        正则匹配银行卡号,
        正则表达式,
        正则表达式类,
        编码_检查,
        进制_二到十,
        进制_八到十,
        进制_十六到十,
        进制_十到二,
        进制_十到八,
        进制_十到十六,
    )
    from .时间 import (  # noqa: F401
        date,
        now,
        创建日期时间,
        取现行时间,
        取现行时间2,
        取现行时间戳,
        日期到时间戳,
        日期时间,
        时钟,
        时钟周期事件,
        时间_设置语言包,
        时间统计,
        时间迭代,
        计时器,
    )
    from .系统 import (  # noqa: F401
        控制台_设置编码为UTF8,
        转换为IP地址,
        写环境变量,
        单行覆盖输出,
        参考_enter,
        取md5,
        取uuid,
        取主机名,
        取执行文件名,
        取数据md5,
        取桌面目录,
        取短id,
        层信息,
        延时,
        异常处理返回类型逻辑型,
        执行python代码,
        报错_列表索引,
        报错_层级,
        报错_按索引取项,
        报错_无属性,
        报错_递归,
        报错_除零,
        报错信息,
        控制台_取当前编码为,
        提取,
        提示,
        数组_随机排序,
        是否为PyInstaller编译后环境,
        标准输入,
        标准输出,
        类型中文化,
        系统_是否为linux系统,
        系统_是否为mac系统,
        系统_是否为window系统,
        结束,
        设置_异常处理_显示信息,
        读环境变量,
        运行,
        运行python代码,
        进度条,
    )
    from .网络 import (  # noqa: F401
        网页_取外网IP,
        ehttp响应类,
        eRequests,
        取本机ip地址,
        屏蔽Requests中的警告信息,
        检测端口是否被占用,
        网址_取域名,
    )


异常显示信息: int
__version__: str

__all__ = []
__all__.extend(基础.__all__)
__all__.extend(文本.__all__)
__all__.extend(时间.__all__)
__all__.extend(文件.__all__)
__all__.extend(系统.__all__)
__all__.extend(网络.__all__)
__all__.extend(数据处理.__all__)
__all__.extend(并发.__all__)
_来源 = {
    名称: 模块
    for 模块 in (基础, 文本, 时间, 文件, 系统, 网络, 数据处理, 并发)
    for 名称 in 模块.__all__
}


def _读取版本() -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("pyefun")
    except PackageNotFoundError:
        import tomllib
        from pathlib import Path

        with (Path(__file__).parents[1] / "pyproject.toml").open("rb") as 文件:
            return tomllib.load(文件)["project"]["version"]


def __getattr__(name: str) -> _Any:
    if name == "__version__":
        对象 = _读取版本()
    elif name in _来源:
        对象 = getattr(_来源[name], name)
        if name == "异常显示信息":
            return 对象
    else:
        raise AttributeError(f"模块 {__name__!r} 没有属性 {name!r}")
    globals()[name] = 对象
    return 对象


def __dir__() -> list[str]:
    return sorted(globals().keys() | _来源.keys() | {"__version__"})


if __name__ != __package__:
    __version__ = _读取版本()
