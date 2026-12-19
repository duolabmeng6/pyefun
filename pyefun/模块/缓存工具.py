"""基于 ubelt 的持久化缓存，需安装 `pyefun[tools]`。默认使用 pickle，请只读取可信目录中的缓存。"""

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
            cfgstr: 保留 None，创建对象时用 key 区分版本。ubelt 1.4 已停用此参数。
        """
        return self.get_fpath(cfgstr)

    def 是否存在(self, cfgstr: str | None = None) -> bool:
        """判断对应版本的缓存文件是否存在。

        Args:
            cfgstr: 保留 None，创建对象时用 key 区分版本。ubelt 1.4 已停用此参数。
        """
        return self.exists(cfgstr)

    def 取缓存文件列表(self, cfgstr: str | None = None) -> list[str]:
        """返回已存在的同前缀缓存文件名，保留 cfgstr 参数供旧代码调用。

        Args:
            cfgstr: 只为兼容旧调用而保留，传入值不会参与文件筛选。
        """
        exist_fnames = list(map(basename, self.existing_versions()))
        return exist_fnames

    def 清空(self, cfgstr: str | None = None) -> None:
        """删除当前版本的缓存文件和关联元数据，文件不存在时跳过。

        Args:
            cfgstr: 保留 None，创建对象时用 key 区分版本。ubelt 1.4 已停用此参数。
        """
        return self.clear(cfgstr)

    def 读入(self, cfgstr: str | None = None) -> Any:
        """从可信缓存读取数据，未命中时返回 None。

        Args:
            cfgstr: 保留 None，创建对象时用 key 区分版本。ubelt 1.4 已停用此参数。

        Returns:
            命中时返回原对象。未命中、关闭缓存或原值就是 None 时都会得到 None。
        """
        return self.tryload(cfgstr)

    def 保存(self, data: Any, cfgstr: str | None = None) -> None:
        """将数据保存到当前版本。

        Args:
            data: 可按当前格式序列化的对象。同一版本再次保存时会覆盖旧数据。
            cfgstr: 保留 None，创建对象时用 key 区分版本。ubelt 1.4 已停用此参数。
        """
        self.save(data, cfgstr)


class 缓存标记(ub.CacheStamp):
    """记录任务是否需要重新执行。使用 key 区分输入版本，ubelt 1.4 不支持在保存时传入产物路径。"""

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
        )

    def 检查标记(self, cfgstr: str | None = None) -> bool | str:
        """标记有效时返回 False，否则返回失效原因。

        Args:
            cfgstr: 保留 None，创建对象时用 key 区分版本。ubelt 1.4 已停用此参数。

        Returns:
            标记有效时为 False，失效时返回原因字符串，例如缺少标记时返回 `no_cert`。
        """
        return self.expired(cfgstr)

    def 保存标记(
        self, cfgstr: str | None = None, product: str | list[str] | None = None
    ) -> dict | None:
        """记录当前任务已完成，供下次调用 `检查标记()` 时判断。

        Args:
            cfgstr: 保留 None，创建对象时用 key 区分版本。ubelt 1.4 已停用此参数。
            product: 旧版产物路径参数。ubelt 1.4 不再接受此处传入路径，请省略。

        Returns:
            启用时写入并返回当前标记字典，关闭时返回 None。

        Raises:
            RuntimeError: 在 ubelt 1.4 中启用标记并传入了非 None 的 cfgstr 或 product。
        """
        return self.renew(cfgstr, product)
