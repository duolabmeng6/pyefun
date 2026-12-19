"""Redis 字符串与列表操作，需要 `pyefun[redis]` 和可用的 Redis 服务。"""

from __future__ import annotations

from typing import Any

import redis


class Redis:
    """封装 redis-py 同步客户端。返回的字符串按 UTF-8 解码，连接在首次操作时建立。"""

    def __init__(self, localhost: str, port: int, db: int = 0) -> None:
        """默认选择编号为 0 的数据库。

        Args:
            localhost: Redis 服务器的主机名或 IP 地址。
            port: Redis 服务的 TCP 端口，常用 6379。
            db: 目标逻辑数据库的编号，从 0 开始。
        """
        pool = redis.ConnectionPool(host=localhost, db=db, port=port, decode_responses=True)
        self.r = redis.Redis(connection_pool=pool)

    def 添加value(
        self,
        key: str,
        value: Any,
        过期时间秒: int | None = None,
        过期时间毫秒: int | None = None,
        nx: bool | None = None,
        xx: bool | None = None,
    ) -> bool | None:
        """写入字符串值，同时可以指定过期时间或写入条件。

        Args:
            key: 要创建或替换的键名。
            value: 字符串、字节串或数字，字典等结构请先序列化。
            过期时间秒: 以秒设置有效期，传正整数。
            过期时间毫秒: 以毫秒设置有效期，与秒数只能选一个。
            nx: 为 True 时仅创建不存在的键。
            xx: 为 True 时仅替换已有的键，与 nx 互斥。

        Returns:
            成功写入返回 True。键的状态不满足 nx 或 xx 条件时返回 None，原值不变。

        Raises:
            DataError: 同时指定两种过期时间，或同时启用 nx 和 xx。
        """
        return self.r.set(key, value, 过期时间秒, 过期时间毫秒, nx, xx)

    def 切片添加(self, key: str, 索引: int, value: Any) -> int:
        """从指定字节偏移覆盖内容，返回写入后的字节数。

        Args:
            key: 目标字符串键，不存在时从空串开始。
            索引: 从 0 开始的字节偏移，超过原长度的空隙会用零字节补齐。
            value: 从指定偏移开始覆盖的内容，不会把原数据向后挪动。
        """
        return self.r.setrange(key, 索引, value)

    def 追加值(self, key: str, value: Any) -> int:
        """在末尾追加数据，返回新字节长度。

        Args:
            key: 目标字符串键，不存在时会新建。
            value: 追加在原内容之后的字符串、字节串或数字。
        """
        return self.r.append(key, value)

    def 自增value(self, key: str, 步长: int = 1) -> int:
        """增加指定整数步长，返回新值。

        Args:
            key: 保存整数的键，不存在时从 0 开始计算。
            步长: 本次累加的整数，可为负数。
        """
        return self.r.incr(key, 步长)

    def 值增加(self, key: str, 增加值: int) -> int:
        """增加指定整数并返回新值。

        Args:
            key: 保存整数的键，不存在时从 0 开始计算。
            增加值: 加到原值上的整数。
        """
        return self.r.incrby(key, 增加值)

    def 自减value(self, key: str, 步长: int = 1) -> int:
        """减少指定整数步长，返回新值。

        Args:
            key: 保存整数的键，不存在时从 0 开始计算。
            步长: 从当前值扣除的整数，负数会使值增大。
        """
        return self.r.decr(key, 步长)

    def 值减少(self, key: str, 减少值: int) -> int:
        """减少指定整数并返回新值。

        Args:
            key: 保存整数的键，不存在时从 0 开始计算。
            减少值: 从原值减去的整数。
        """
        return self.r.decrby(key, 减少值)

    def 获取value(self, key: str) -> str | None:
        """读取字符串，键不存在时返回 None。

        Args:
            key: 要读取的字符串键名。
        """
        return self.r.get(key)

    def 获取多个value(self, keys: str | list[str], *args) -> list[str | None]:
        """按传入顺序返回多个值，不存在的位置为 None。

        Args:
            keys: 一个字符串键名或按读取顺序排列的键名列表。
            args: 额外的字符串键名，按传入顺序追加到查询中。
        """
        return self.r.mget(keys, *args)

    def 获取并修改(self, key: str, value: Any) -> str | None:
        """替换字符串值并返回原值，键原先不存在时返回 None。

        Args:
            key: 要读取并替换的字符串键名。
            value: 替换后的内容，写入时会清除该键原有的过期时间。
        """
        return self.r.getset(key, value)

    def 切片获取(self, key: str, start: int, end: int) -> str:
        """读取字节范围。读取中文时请确保两端没有截断 UTF-8 字符。

        Args:
            key: 要读取的字符串键名。
            start: 起始字节位置，从 0 开始，负数从末尾倒数。
            end: 最后一个字节的位置，传 -1 读到末尾。

        Returns:
            指定范围解码后的文本。范围超出整个值或键不存在时返回空字符串。

        Raises:
            UnicodeDecodeError: 取出的字节不能按 UTF-8 解码。
        """
        return self.r.getrange(key, start, end)

    def key是否存在(self, key: str) -> int:
        """存在时返回 1，否则返回 0。

        Args:
            key: 要检查的键名，适用于任意 Redis 数据类型。
        """
        return self.r.exists(key)

    def 获取key存在时间(self, key: str) -> int:
        """返回剩余秒数，-1 表示永不过期，-2 表示键不存在。

        Args:
            key: 要查询剩余有效期的键名。
        """
        return self.r.ttl(key)

    def 设置key存在时间(self, key: str, 时间: int) -> bool:
        """重设已有键的有效期，键不存在时返回 False。

        Args:
            key: 要设置有效期的已有键名。
            时间: 从现在起保留的秒数，传 0 或负数会立即删除已有键。
        """
        return self.r.expire(key, 时间)

    def 移动key位置(self, key: str, dbindex数据库: int) -> bool:
        """移动键到另一个逻辑数据库。源键不存在或目标已有同名键时返回 False。

        Args:
            key: 当前逻辑数据库中待移动的键名。
            dbindex数据库: 目标数据库编号，须与当前数据库不同。
        """
        return self.r.move(key, dbindex数据库)

    def 获取全部key(self) -> list[str]:
        """获取当前库所有键，大数据库应直接使用 scan_iter 迭代。"""
        return self.r.keys()

    def 获取key数量(self) -> int:
        """统计当前数据库中的键数。"""
        return self.r.dbsize()

    def 删除(self, key: str) -> int:
        """删除键，返回实际删除数量。

        Args:
            key: 当前数据库中要永久删除的单个键名。
        """
        return self.r.delete(key)

    def 查看value类型(self, key: str) -> str:
        """返回 Redis 类型名，例如 `string`、`list`。键不存在时返回 `none`。

        Args:
            key: 要查询数据类型的键名。
        """
        return self.r.type(key)

    def 清空当前库(self) -> bool:
        """永久删除当前库的所有键。"""
        return self.r.flushdb()

    def 清空全部数据(self) -> bool:
        """永久删除 Redis 实例全部数据库的所有键。"""
        return self.r.flushall()

    def 切换数据库(self) -> None:
        """历史空操作。切换数据库请新建指定 db 的 Redis 对象。"""
        return

    def list添加尾(self, key: str, *value: Any) -> int:
        """按参数顺序追加至列表尾，返回列表长度。

        Args:
            key: 待追加的列表键，不存在时会创建。
            value: 按顺序传入一个或多个元素。要展开 Python 列表请用 `*列表`。
        """
        return self.r.rpush(key, *value)

    def list添加头(self, key: str, *value: Any) -> int:
        """把一个或多个元素插入列表头部，返回操作后的列表长度。

        Args:
            key: 待插入的列表键，不存在时会创建。
            value: 依次压入表头的一个或多个元素，最后传入的排在最前。
        """
        return self.r.lpush(key, *value)

    def 获取list长度(self, key: str) -> int:
        """返回列表长度，键不存在时返回零。

        Args:
            key: Redis 列表的键名。
        """
        return self.r.llen(key)

    def list获取(
        self, key: str, index: int | None = None, start: int | None = None, end: int | None = None
    ) -> str | list[str] | None:
        """按下标取单个元素，或按闭区间取一组元素。

        Args:
            key: Redis 列表的键名。
            index: 读取单个元素的位置，从 0 开始，-1 表示末尾。指定后忽略区间。
            start: 区间起点，包含该位置，可用负数从末尾倒数。
            end: 区间终点，包含该位置。只传起点或终点会返回全部元素。

        Returns:
            指定下标时返回该元素，越界返回 None。查询区间时返回元素列表，没有匹配项时返回空列表。
        """
        if index is not None:
            return self.r.lindex(key, index)
        if start is not None and end is not None:
            return self.r.lrange(key, start, end)
        return self.r.lrange(key, 0, -1)

    def list下标赋值(self, key: str, index: int, value: Any) -> bool:
        """按下标覆盖元素，索引从零开始。

        Args:
            key: 要修改的已有列表键。
            index: 从 0 开始的位置，可用负数从末尾倒数。
            value: 用于覆盖原元素的内容。

        Raises:
            ResponseError: 键不存在、下标越界或值不是列表。
        """
        return self.r.lset(key, index, value)

    def list删除多个value(self, key: str, 数量: int, value: Any) -> int:
        """删除指定数量的匹配元素，返回实际删除数量。

        Args:
            key: Redis 列表的键名。
            数量: 正数从头部查找，负数从尾部查找，最多删除其绝对值个匹配项。0 表示全部。
            value: 要匹配并删除的元素值。
        """
        return self.r.lrem(key, 数量, value)

    def list删除首(self, key: str) -> str | None:
        """返回并删除表头，空列表返回 None。

        Args:
            key: 要弹出第一个元素的列表键。
        """
        return self.r.lpop(key)

    def list删除尾(self, key: str) -> str | None:
        """返回并删除表尾，空列表返回 None。

        Args:
            key: 要弹出最后一个元素的列表键。
        """
        return self.r.rpop(key)

    def list元素移动(self, srckey: str, dstkey: str) -> str | None:
        """把源列表的尾部元素移到目标列表头部，返回被移动的值。源列表为空时返回 None。

        Args:
            srckey: 取出尾部元素的源列表键。
            dstkey: 接收元素的目标列表键。与源键相同时把末尾元素转到开头。
        """
        return self.r.rpoplpush(srckey, dstkey)
