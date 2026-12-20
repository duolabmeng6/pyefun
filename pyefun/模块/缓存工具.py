"""基于 ubelt 的持久化缓存，需安装 `pyefun[tools]`。默认使用 pickle，请只读取可信目录中的缓存。"""

from __future__ import annotations

from copy import copy
from os.path import basename
from typing import Any

import ubelt as ub


def _选择版本(原件: ub.Cacher, cfgstr: str | None) -> ub.Cacher:
    """给单次操作选择版本，避免覆盖同一实例的默认配置。"""
    if cfgstr is None:
        return 原件
    版本 = copy(原件)
    版本.depends = ub.hash_data((原件.depends, cfgstr))
    版本.cfgstr = None  # ubelt 在首次取路径时会缓存 depends 的摘要。
    return 版本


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
        """设置缓存位置、版本和存储格式。

        Args:
            前缀: 同类缓存共用的文件名前缀。
            key: 区分版本的输入数据或配置。内容改变时使用另一份缓存。
            缓存目录: 保存缓存文件的可信目录，默认是当前工作目录下的 cache 子目录。
            扩展名: 以点开头的后缀。默认 `.pkl` 使用 pickle，`.json` 使用 JSON。
            启用: 是否启用读写。关闭后读入返回 None，保存不写文件。
            信息级别: ubelt 的日志详细程度。设为 0 可关闭缓存日志。
            哈希类型: ubelt 压缩较长配置标识时采用的摘要算法。
            协议版本: 写入 pickle 文件所用的协议编号，读取环境需支持该版本。

        Raises:
            ValueError: 提供的非空扩展名没有以点开头。
        """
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
        """返回当前缓存路径，无需文件已存在。

        Args:
            cfgstr: 本次操作的版本标识。省略时只使用 key，不同标识分别保存。
        """
        return _选择版本(self, cfgstr).get_fpath()

    def 是否存在(self, cfgstr: str | None = None) -> bool:
        """判断对应版本的缓存文件是否存在。

        Args:
            cfgstr: 本次操作的版本标识。省略时只使用 key，不同标识分别保存。
        """
        return _选择版本(self, cfgstr).exists()

    def 取缓存文件列表(self, cfgstr: str | None = None) -> list[str]:
        """返回已存在的同前缀缓存文件名，保留 cfgstr 参数供旧代码调用。

        Args:
            cfgstr: 只为兼容旧调用而保留，传入值不会参与文件筛选。
        """
        return [basename(文件) for 文件 in self.existing_versions()]

    def 清空(self, cfgstr: str | None = None) -> None:
        """删除当前版本的缓存文件和关联元数据，文件不存在时跳过。

        Args:
            cfgstr: 本次操作的版本标识。省略时只使用 key，不同标识分别保存。
        """
        return _选择版本(self, cfgstr).clear()

    def 读入(self, cfgstr: str | None = None) -> Any:
        """从可信缓存读取数据，未命中时返回 None。

        Args:
            cfgstr: 本次操作的版本标识。省略时只使用 key，不同标识分别保存。

        Returns:
            命中时返回原对象。未命中、关闭缓存或原值就是 None 时都会得到 None。
        """
        return _选择版本(self, cfgstr).tryload()

    def 保存(self, data: Any, cfgstr: str | None = None) -> None:
        """将数据保存到当前版本。

        Args:
            data: 可按当前格式序列化的对象。同一版本再次保存时会覆盖旧数据。
            cfgstr: 本次操作的版本标识。省略时只使用 key，不同标识分别保存。
        """
        _选择版本(self, cfgstr).save(data)


class 缓存标记(ub.CacheStamp):
    """记录任务是否需要重新执行。标记单独保存到 .stamp 文件，避免覆盖同名数据缓存。"""

    def __init__(
        self,
        前缀: str = "cache",
        key: Any = "",
        缓存目录: str = "./cache/",
        启用: bool = True,
        信息级别: int = 3,
        哈希类型: str = "sha1",
    ) -> None:
        """为任务创建完成标记，便于下次判断是否需要重新执行。

        Args:
            前缀: 同类缓存共用的文件名前缀。
            key: 区分版本的输入数据或配置。内容改变时使用另一份缓存。
            缓存目录: 保存缓存文件的可信目录，默认是当前工作目录下的 cache 子目录。
            启用: 是否写入并检查标记，关闭时检查会得到 disabled。
            信息级别: ubelt 的日志详细程度。设为 0 可关闭缓存日志。
            哈希类型: ubelt 检查关联产物时使用的摘要算法。
        """
        super().__init__(
            fname=前缀,
            depends=ub.hash_data(key),
            dpath=缓存目录,
            verbose=信息级别,
            enabled=启用,
            hasher=哈希类型,
            ext=".stamp",
        )

    def _选择标记(self, cfgstr: str | None) -> 缓存标记:
        标记 = copy(self)
        标记.cacher = _选择版本(self.cacher, cfgstr)
        return 标记

    def 检查标记(self, cfgstr: str | None = None) -> bool | str:
        """标记有效时返回 False，否则返回失效原因。

        Args:
            cfgstr: 本次操作的版本标识。省略时只使用 key，不同标识分别保存。

        Returns:
            标记有效时为 False，失效时返回原因字符串，例如缺少标记时返回 `no_cert`。
        """
        标记 = self._选择标记(cfgstr)
        if 标记.product is None and 标记.cacher.enabled:
            记录 = 标记.cacher.tryload(on_error="clear")
            if 记录 is not None:
                标记.product = 记录.get("product")
        return 标记.expired()

    def 保存标记(
        self, cfgstr: str | None = None, product: str | list[str] | None = None
    ) -> dict | None:
        """记录当前任务已完成，供下次调用 `检查标记()` 时判断。

        Args:
            cfgstr: 本次操作的版本标识。省略时只使用 key，不同标识分别保存。
            product: 一个或多个已存在的产物路径。再次检查时，产物缺失或变化会使标记失效。

        Returns:
            启用时写入并返回当前标记字典，关闭时返回 None。

        Raises:
            OSError: 已启用标记，但指定的产物不存在或无法读取。
        """
        标记 = self._选择标记(cfgstr)
        if product is not None:
            标记.product = product
        return 标记.renew()
