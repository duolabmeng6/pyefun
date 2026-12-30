"""读写 INI 文本和 UTF-8 配置文件。"""

from __future__ import annotations

from configparser import ConfigParser
from io import StringIO
from os import PathLike
from pathlib import Path

from pyefun.核心支持库._安全写入 import _安全覆盖

__all__ = ["配置项"]


class 配置项(ConfigParser):
    """读写 INI 配置，沿用 ConfigParser 的插值和键名大小写规则。

    用 `配置项()` 创建空配置。有文本时调用 `加载`，有文件路径时调用 `加载从文件`。
    修改只在内存中生效。要写回已加载的文件，请调用 `保存()`。
    """

    # ConfigParser 保存的原始项，不含从默认节继承的值。
    _sections: dict[str, dict[str, str]]
    _defaults: dict[str, str]

    def __init__(self, 内容: str = "") -> None:
        """创建一份配置。省略内容时，从空配置开始。

        Args:
            内容: 用于初始化的 INI 文本。
        """
        super().__init__()
        self.文件路径: str | PathLike[str] = ""
        if 内容:
            self.加载(内容)

    def 加载(self, 内容: str) -> 配置项:
        """把 INI 文本合并到当前配置。同一节中的同名项会被覆盖，其他项保留。

        合并时可以更新已有键。一次传入的文本中，节名和同节内的键名不能重复。
        如果解析失败，已有的配置、默认值和保存路径保持不变。

        Args:
            内容: 包含节名和键值对的 INI 文本。读取文件请用 `加载从文件`。

        Returns:
            当前配置对象，可继续调用 `读配置项` 等方法。

        Raises:
            MissingSectionHeaderError: 第一项前缺少节名，例如 `[窗口]`。
            DuplicateSectionError: 本次传入的文本重复声明了同一个普通节。
            DuplicateOptionError: 本次传入的文本在同一节中重复定义了同一个键。

        Examples:
            from pyefun.数据处理 import 配置项

            设置 = 配置项("[窗口]\\n宽度=800\\n高度=600")
            设置.加载("[窗口]\\n宽度=1024")

            assert 设置.读配置项("窗口", "宽度") == "1024"
            assert 设置.读配置项("窗口", "高度") == "600"
        """
        if not self._sections and not self._defaults:
            try:
                self.read_string(内容)
            except BaseException:
                self.clear()
                self._defaults.clear()
                raise
            return self

        # 先解析再合并。read_dict 会把继承项写进每个节，并提前校验百分号。
        新配置 = 配置项()
        新配置.default_section = self.default_section
        新配置.optionxform = self.optionxform
        新配置.SECTCRE = self.SECTCRE
        新配置.read_string(内容)
        self._defaults.update(新配置._defaults)
        for 节, 选项 in 新配置._sections.items():
            if not self.has_section(节):
                self.add_section(节)
            self._sections[节].update(选项)
        return self

    def 加载从文件(self, 文件路径: str | PathLike[str]) -> 配置项:
        """读取 UTF-8 文件并合并配置。合并规则同 `加载`。成功后，调用 `保存()` 会写回这个文件。

        Args:
            文件路径: INI 文件的位置，支持字符串和 `pathlib.Path`。

        Returns:
            当前配置对象。

        Raises:
            FileNotFoundError: 找不到指定的文件。
            UnicodeDecodeError: 文件内容无法按 UTF-8 解码。
            Error: INI 语法错误时抛出对应的 configparser.Error 子类，保留原配置和保存路径。
        """
        self.加载(Path(文件路径).read_text(encoding="utf-8-sig"))
        self.文件路径 = 文件路径
        return self

    def 保存(self) -> None:
        """以 UTF-8 写回文件，失败时保留原件。未指定文件路径时不执行写入。"""
        if self.文件路径:
            with _安全覆盖(self.文件路径) as 暂存:
                暂存.write_text(self.取数据(), encoding="utf-8")

    def 取所有项名(self, 节名: str) -> list[str]:
        """列出指定节的项名，包含从默认节继承的项。

        Args:
            节名: 方括号内的节名，省去方括号。
        """
        return self.options(节名)

    def 取所有项名和值(self, 节名: str) -> list[tuple[str, str]]:
        """列出指定节的项名与插值后的值。

        Args:
            节名: 方括号内的节名，省去方括号。
        """
        return self.items(节名)

    def 取所有节名(self) -> list[str]:
        """列出默认节以外的所有节名。"""
        return self.sections()

    def 读配置项(self, 节名称: str, 配置项名称: str, 默认值: str = "") -> str:
        """读取指定节中的配置项。只有节或项不存在时，才会返回默认值。

        Args:
            节名称: 方括号内的名称，例如 `窗口`。
            配置项名称: 等号左侧的名称，例如 `宽度`。
            默认值: 找不到配置项时返回的文本。

        Returns:
            配置值或默认值。即使内容是数字，结果也是字符串。
        """
        return self.get(节名称, 配置项名称, fallback=默认值)

    def 写配置项(self, 节名称: str, 配置项名称: str, 值: str) -> None:
        """写入字符串值，自动创建缺少的节。调用 `保存()` 后才会写回文件。

        Args:
            节名称: 要更新的节名，无需方括号。
            配置项名称: 要新增或修改的项名。
            值: 要写入的文本。
        """
        if 节名称 != self.default_section and not self.has_section(节名称):
            self.add_section(节名称)
        self.set(节名称, 配置项名称, 值)

    def 删除配置项(self, 节名称: str, 配置项名称: str) -> bool:
        """删除节中的一个配置项。

        Args:
            节名称: 要修改的节名，省去方括号。
            配置项名称: 要删除的键，例如 `宽度`。只删除该节中显式定义的项。

        Returns:
            删除成功时返回 `True`。该节存在但没有指定项时返回 `False`。

        Raises:
            NoSectionError: 指定的节不存在。
        """
        return self.remove_option(节名称, 配置项名称)

    def 删除节名(self, 节名称: str) -> bool:
        """删除整节并返回是否已删除。

        Args:
            节名称: 要连同所有配置项一起移除的节名，省去方括号。
        """
        return self.remove_section(节名称)

    def 取数据(self) -> str:
        """返回可重新加载的 INI 文本。"""
        with StringIO() as 输出:
            self.write(输出)
            return 输出.getvalue()

    def 取所有结果(self) -> dict[str, dict[str, str]]:
        """按节返回嵌套字典，各节包含从默认节继承的键值对。"""
        return {节名: dict(self.取所有项名和值(节名)) for 节名 in self.取所有节名()}

    def 读配置项逻辑值(self, 节名称: str, 配置项名称: str, 默认值: bool = False) -> bool:
        """读取开关，只有文本 `"1"` 表示开启。其他已存在的值均表示关闭。

        Args:
            节名称: 开关所在的节名。
            配置项名称: 开关的项名。
            默认值: 仅在节或项不存在时使用。
        """
        值 = self.get(节名称, 配置项名称, fallback=None)
        return 默认值 if 值 is None else 值 == "1"
