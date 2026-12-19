"""基于 re 的正则表达式接口，保留精易风格的匹配结果访问方式。"""

import re
from typing import Literal, Self

_匹配项 = str | tuple[str, ...]


class 正则:
    """re 模式常量的中文别名，可用按位或运算符组合。"""

    只匹配ASCII = re.A
    忽略大小写 = re.I
    语言依赖 = re.L
    多行模式 = re.M
    点dot匹配全部字符 = re.S
    只匹配Unicode = re.U
    允许注释 = re.X


class 正则表达式:
    """编译一次表达式，多次搜索或替换文本。默认忽略大小写并使用多行模式。"""

    def __init__(
        self, 正则表达式文本: str = "", 模式: int = 正则.忽略大小写 | 正则.多行模式
    ) -> None:
        """按指定模式编译初始表达式。"""
        self.创建(正则表达式文本, 模式)

    def 创建(self, 正则表达式文本: str, 模式: int = 正则.忽略大小写 | 正则.多行模式) -> Self:
        """重新编译表达式并清空上次结果，返回当前对象。"""
        self.prog = re.compile(正则表达式文本, flags=模式)
        self.res: list[_匹配项] = []
        return self

    def 搜索(self, 内容: str) -> list[_匹配项]:
        """按 re.findall 的规则返回所有匹配，多个捕获组的结果为元组列表。"""
        self.res = self.prog.findall(内容)
        return self.res

    def 替换(self, 用作替换的文本: str, 内容: str = "") -> str:
        """替换所有匹配，支持 re.sub 的分组引用。"""
        return self.prog.sub(用作替换的文本, 内容)


class 正则表达式类:
    """兼容精易的链式正则接口，匹配索引与捕获组索引均从零开始。"""

    def __init__(
        self,
        正则表达式文本: str = "",
        被搜索的文本: str = "",
        是否区分大小写: bool = False,
        是否匹配多行: bool = True,
    ) -> None:
        """编译表达式并保存初次匹配结果，允许稍后再调用创建。"""
        self.创建(正则表达式文本, 被搜索的文本, 是否区分大小写, 是否匹配多行)

    def 创建(
        self,
        正则表达式文本: str,
        被搜索的文本: str = "",
        是否区分大小写: bool = False,
        是否匹配多行: bool = True,
    ) -> Self:
        """编译表达式并搜索初始文本。

        Args:
            正则表达式文本: 传入空串表示尚未设置表达式，匹配结果为空列表。
            被搜索的文本: 首次搜索的文本。
            是否区分大小写: 默认忽略大小写。
            是否匹配多行: 是否允许行首、行尾锚点匹配每一行。

        Returns:
            当前对象，可继续调用匹配、取结果或替换。
        """
        self.模式 = 0 if 是否区分大小写 else re.I
        if 是否匹配多行:
            self.模式 |= re.M
        self.正则表达式文本 = 正则表达式文本
        self.prog = re.compile(正则表达式文本 or r"(?!)", flags=self.模式)
        return self.匹配(被搜索的文本)

    def 匹配(self, 被搜索的文本: str, 模式: int = 0) -> Self:
        """保存全部匹配并返回当前对象。非零模式只覆盖本次搜索的标志。"""
        表达式 = re.compile(self.prog.pattern, flags=模式) if 模式 else self.prog
        self.res: list[_匹配项] = 表达式.findall(被搜索的文本)
        self.被搜索的文本 = 被搜索的文本
        # 允许注释等临时模式可能改变表达式实际包含的捕获组数量。
        self._捕获组数 = 表达式.groups
        return self

    def 取匹配数量(self) -> int:
        """返回上次搜索的匹配项数。"""
        return len(self.res)

    def 取匹配文本(self, 匹配索引: int) -> _匹配项 | Literal[False]:
        """返回指定项的字符串或捕获组元组，越界时返回 False。"""
        try:
            return self.res[匹配索引]
        except IndexError:
            return False

    def 取子匹配文本(self, 匹配索引: int, 子表达式索引: int) -> str | Literal[False]:
        """返回指定捕获组的完整文本。没有捕获组或索引越界时返回 False。"""
        if not self.取子匹配数量():
            return False
        try:
            匹配项 = self.res[匹配索引]
            分组 = (匹配项,) if isinstance(匹配项, str) else 匹配项
            return 分组[子表达式索引]
        except IndexError:
            return False

    def 取子匹配数量(self) -> int:
        """返回每项的捕获组数，无匹配时返回 0。"""
        # 旧版实例只保存了默认表达式和匹配结果。
        return getattr(self, "_捕获组数", self.prog.groups) if self.res else 0

    def 取结果(self) -> list[_匹配项]:
        """返回最近一次搜索的 re.findall 结果。"""
        return self.res

    def 替换(self, 用作替换的文本: str, 被搜索的文本: str = "") -> str:
        """替换所有匹配，目标为空时沿用上次指定的文本。"""
        if 被搜索的文本:
            self.被搜索的文本 = 被搜索的文本
        return self.prog.sub(用作替换的文本, self.被搜索的文本)
