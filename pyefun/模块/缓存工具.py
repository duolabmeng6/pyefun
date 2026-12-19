"""基于 ubelt 的持久化缓存。默认 pickle 格式只应用于可信目录。"""

from __future__ import annotations

from os.path import basename
from typing import Any

import ubelt as ub


class 缓存(ub.Cacher):
    """以 key 的摘要区分同前缀的数据版本，默认保存至当前目录下的 cache。"""

    def __init__(
        self,
        前缀: str = "cache",
        key: Any = "",
        缓存目录: str = "./cache/",
        扩展名: str = ".pkl",
        启用: bool = True,
        信息级别: int = 3,
        哈希类型: str = "sha1",
        协议版本: int = 4,
    ) -> None:
        super().__init__(
            fname=前缀,
            depends=ub.hash_data(key),
            dpath=缓存目录,
            ext=扩展名,
            verbose=信息级别,
            enabled=启用,
            hasher=哈希类型,
            protocol=协议版本,
        )

    def 取缓存文件路径(self, cfgstr: str | None = None) -> str:
        """返回当前缓存路径，无需文件已存在。"""
        return self.get_fpath(cfgstr)

    def 是否存在(self, cfgstr: str | None = None) -> bool:
        """判断对应版本的缓存文件是否存在。"""
        return self.exists(cfgstr)

    def 取缓存文件列表(self, cfgstr: str | None = None) -> list[str]:
        """返回已存在的同前缀缓存文件名，保留 cfgstr 参数供旧代码调用。"""
        exist_fnames = list(map(basename, self.existing_versions()))
        return exist_fnames

    def 清空(self, cfgstr: str | None = None) -> None:
        """删除当前版本的缓存。"""
        return self.clear(cfgstr)

    def 读入(self, cfgstr: str | None = None) -> Any:
        """从可信缓存读取数据，未命中时返回 None。"""
        return self.tryload(cfgstr)

    def 保存(self, data: Any, cfgstr: str | None = None) -> None:
        """将数据保存到当前版本。"""
        self.save(data, cfgstr)


class 缓存标记(ub.CacheStamp):
    """记录任务是否需要重新执行，可选关联产物路径。"""

    def __init__(
        self,
        前缀: str = "cache",
        key: Any = "",
        缓存目录: str = "./cache/",
        启用: bool = True,
        信息级别: int = 3,
        哈希类型: str = "sha1",
    ) -> None:
        super().__init__(
            fname=前缀,
            depends=ub.hash_data(key),
            dpath=缓存目录,
            verbose=信息级别,
            enabled=启用,
            hasher=哈希类型,
        )

    def 检查标记(self, cfgstr: str | None = None) -> bool | str:
        """标记有效时返回 False，否则返回失效原因。"""
        return self.expired(cfgstr)

    def 保存标记(
        self, cfgstr: str | None = None, product: str | list[str] | None = None
    ) -> dict | None:
        """记录当前状态和可选产物，禁用时返回 None。"""
        return self.renew(cfgstr, product)
