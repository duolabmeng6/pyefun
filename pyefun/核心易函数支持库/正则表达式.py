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
        """按指定模式编译初始表达式。

        Args:
            正则表达式文本: 符合 Python re 语法的模式。空模式会匹配字符之间和两端的空位置。
            模式: 正则标志位。默认忽略大小写并启用多行模式，传 0 可取消这两个选项。

        Raises:
            re.error: 编译时发现正则表达式语法无效。
        """
        self.创建(正则表达式文本, 模式)

    def 创建(self, 正则表达式文本: str, 模式: int = 正则.忽略大小写 | 正则.多行模式) -> Self:
        """重新编译表达式并清空上次结果，返回当前对象。

        Args:
            正则表达式文本: 符合 Python re 语法的模式。空模式会匹配字符之间和两端的空位置。
            模式: 正则标志位。默认忽略大小写并启用多行模式，传 0 可取消这两个选项。

        Raises:
            re.error: 编译时发现正则表达式语法无效。
        """
        self.prog = re.compile(正则表达式文本, flags=模式)
        self.res: list[_匹配项] = []
        return self

    def 搜索(self, 内容: str) -> list[_匹配项]:
        """按 re.findall 的规则查找所有匹配。

        Args:
            内容: 要查找所有非重叠匹配的字符串。本次结果会替换上次结果。

        Returns:
            无捕获组时返回整段匹配，有一个组时返回该组文本，多个组时每项为元组。无匹配时返回空列表。

        Examples:
            from pyefun.文本 import 正则表达式

            规则 = 正则表达式("([甲乙])=([0-9]+)")
            assert 规则.搜索("甲=12 乙=7") == [("甲", "12"), ("乙", "7")]
        """
        self.res = self.prog.findall(内容)
        return self.res

    def 替换(self, 用作替换的文本: str, 内容: str = "") -> str:
        """替换所有匹配，支持 re.sub 的分组引用。

        Args:
            用作替换的文本: 新内容，允许引用捕获组。传空串可删除匹配片段。
            内容: 本次要处理的原文。省略时处理空串，不复用上次搜索的内容。
        """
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
        """编译表达式并保存初次匹配结果，允许稍后再调用创建。

        Args:
            正则表达式文本: Python re 表达式。空串表示尚未指定规则，不产生匹配项。
            被搜索的文本: 创建对象时立即搜索的内容。
            是否区分大小写: True 要求字母大小写一致。
            是否匹配多行: 开启后，行首和行尾锚点可以匹配每一行。

        Raises:
            re.error: 编译时发现正则表达式语法无效。
        """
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

        Raises:
            re.error: 编译时发现正则表达式语法无效。
        """
        self.模式 = 0 if 是否区分大小写 else re.I
        if 是否匹配多行:
            self.模式 |= re.M
        self.正则表达式文本 = 正则表达式文本
        self.prog = re.compile(正则表达式文本 or r"(?!)", flags=self.模式)
        return self.匹配(被搜索的文本)

    def 匹配(self, 被搜索的文本: str, 模式: int = 0) -> Self:
        """重新搜索并保存全部匹配。

        Args:
            被搜索的文本: 要搜索的新文本。原有搜索结果会被替换。
            模式: 传 0 沿用创建时的标志，非零值只用于本次匹配，不会叠加到原标志上。

        Returns:
            当前对象，可继续调用取匹配数量或取结果。
        """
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
        """读取指定的匹配结果，越界时返回 False。

        Args:
            匹配索引: 上次搜索结果中的位置，0 是第一项，-1 是最后一项。

        Returns:
            没有捕获组时返回整段匹配，一个组时返回该组文本，多个组时返回元组。
        """
        try:
            return self.res[匹配索引]
        except IndexError:
            return False

    def 取子匹配文本(self, 匹配索引: int, 子表达式索引: int) -> str | Literal[False]:
        """返回指定捕获组的完整文本。没有捕获组或索引越界时返回 False。

        Args:
            匹配索引: 选择第几条匹配结果，从 0 开始，-1 表示最后一条。
            子表达式索引: 选择该结果中的第几个捕获组。0 表示第一个组，-1 表示最后一个组。

        Examples:
            from pyefun.文本 import 正则表达式类

            记录 = 正则表达式类("([甲乙])=([0-9]+)", "甲=12 乙=7")
            assert 记录.取匹配数量() == 2
            assert 记录.取子匹配文本(1, 0) == "乙"
            assert 记录.取子匹配文本(1, 1) == "7"
            assert 记录.取子匹配文本(2, 0) is False
        """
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
        """返回最近一次搜索的 re.findall 结果。修改该列表也会改变对象保存的匹配结果。"""
        return self.res

    def 替换(self, 用作替换的文本: str, 被搜索的文本: str = "") -> str:
        """替换所有匹配，目标为空时沿用上次指定的文本。

        Args:
            用作替换的文本: 替换每个匹配项的内容，支持 re.sub 的分组引用。
            被搜索的文本: 非空时保存为后续替换的目标。传空串或省略时复用上次保存的文本。

        Returns:
            替换后的新字符串。调用不会刷新取结果返回的匹配列表。
        """
        if 被搜索的文本:
            self.被搜索的文本 = 被搜索的文本
        return self.prog.sub(用作替换的文本, self.被搜索的文本)
