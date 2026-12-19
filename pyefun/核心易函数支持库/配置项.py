"""读写 INI 文本和 UTF-8 配置文件。"""

from __future__ import annotations

from configparser import ConfigParser
from io import StringIO
from os import PathLike
from pathlib import Path

__all__ = ["配置项"]


class 配置项(ConfigParser):
    """提供中文 INI 操作方法，沿用 ConfigParser 的插值和键名大小写规则。"""

    def __init__(self, 内容: str = "") -> None:
        super().__init__()
        self.文件路径: str | PathLike[str] = ""
        if 内容:
            self.加载(内容)

    def 加载(self, 内容: str) -> 配置项:
        """合并 INI 文本并返回自身。已有同名配置项会被覆盖。"""
        self.read_string(内容)
        return self

    def 加载从文件(self, 文件路径: str | PathLike[str]) -> 配置项:
        """读取 UTF-8 文件并返回自身。成功后将该路径作为保存目标。"""
        self.加载(Path(文件路径).read_text(encoding="utf-8-sig"))
        self.文件路径 = 文件路径
        return self

    def 保存(self) -> None:
        """以 UTF-8 写回文件，未指定文件路径时不执行写入。"""
        if self.文件路径:
            Path(self.文件路径).write_text(self.取数据(), encoding="utf-8")

    def 取所有项名(self, 节名: str) -> list[str]:
        """列出指定节的项名，包含从默认节继承的项。"""
        return self.options(节名)

    def 取所有项名和值(self, 节名: str) -> list[tuple[str, str]]:
        """列出指定节的项名与插值后的值。"""
        return self.items(节名)

    def 取所有节名(self) -> list[str]:
        """列出默认节以外的所有节名。"""
        return self.sections()

    def 读配置项(self, 节名称: str, 配置项名称: str, 默认值: str = "") -> str:
        """读取配置项，仅在节或项不存在时返回默认值。"""
        return self.get(节名称, 配置项名称, fallback=默认值)

    def 写配置项(self, 节名称: str, 配置项名称: str, 值: str) -> None:
        """写入字符串值，自动创建缺少的节。"""
        if 节名称 != self.default_section and not self.has_section(节名称):
            self.add_section(节名称)
        self.set(节名称, 配置项名称, 值)

    def 删除配置项(self, 节名称: str, 配置项名称: str) -> bool:
        """删除指定项并返回是否已删除。节不存在时抛出 NoSectionError。"""
        return self.remove_option(节名称, 配置项名称)

    def 删除节名(self, 节名称: str) -> bool:
        """删除整节并返回是否已删除。"""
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
        """仅将文本 1 视为真。节或项不存在时返回默认值。"""
        值 = self.get(节名称, 配置项名称, fallback=None)
        return 默认值 if 值 is None else 值 == "1"
