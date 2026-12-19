"""Redis 字符串与列表操作，需要 redis 包。"""

from __future__ import annotations

from typing import Any

import redis


class Redis:
    """封装 redis-py 同步客户端。返回的字符串按 UTF-8 解码，连接在首次操作时建立。"""

    def __init__(self, localhost: str, port: int, db: int = 0) -> None:
        """默认选择编号为 0 的数据库。"""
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
        """写入键值。nx 仅在键不存在时写入，xx 仅在键存在时写入，两者互斥。"""
        return self.r.set(key, value, 过期时间秒, 过期时间毫秒, nx, xx)

    def 切片添加(self, key: str, 索引: int, value: Any) -> int:
        """从指定字节偏移写入，返回新字节长度。"""
        return self.r.setrange(key, 索引, value)

    def 追加值(self, key: str, value: Any) -> int:
        """在末尾追加数据，返回新字节长度。"""
        return self.r.append(key, value)

    def 自增value(self, key: str, 步长: int = 1) -> int:
        """增加指定整数步长，返回新值。"""
        return self.r.incr(key, 步长)

    def 值增加(self, key: str, 增加值: int) -> int:
        """增加指定整数并返回新值。"""
        return self.r.incrby(key, 增加值)

    def 自减value(self, key: str, 步长: int = 1) -> int:
        """减少指定整数步长，返回新值。"""
        return self.r.decr(key, 步长)

    def 值减少(self, key: str, 减少值: int) -> int:
        """减少指定整数并返回新值。"""
        return self.r.decrby(key, 减少值)

    def 获取value(self, key: str) -> str | None:
        """读取字符串，键不存在时返回 None。"""
        return self.r.get(key)

    def 获取多个value(self, keys: str | list[str], *args) -> list[str | None]:
        """按传入顺序返回多个值，不存在的位置为 None。"""
        return self.r.mget(keys, *args)

    def 获取并修改(self, key: str, value: Any) -> str | None:
        """设置新值并获取原来的值"""
        return self.r.getset(key, value)

    def 切片获取(self, key: str, start: int, end: int) -> str:
        """读取指定字节范围，包含结束位置。"""
        return self.r.getrange(key, start, end)

    def key是否存在(self, key: str) -> int:
        """存在时返回 1，否则返回 0。"""
        return self.r.exists(key)

    def 获取key存在时间(self, key: str) -> int:
        """返回剩余秒数，-1 表示永不过期，-2 表示键不存在。"""
        return self.r.ttl(key)

    def 设置key存在时间(self, key: str, 时间: int) -> bool:
        """设置过期时间，单位为秒。"""
        return self.r.expire(key, 时间)

    def 移动key位置(self, key: str, dbindex数据库: int) -> bool:
        """将键移动到指定数据库。"""
        return self.r.move(key, dbindex数据库)

    def 获取全部key(self) -> list[str]:
        """获取当前库所有键，大数据库应直接使用 scan_iter 迭代。"""
        return self.r.keys()

    def 获取key数量(self) -> int:
        """返回当前数据库中key的数目"""
        return self.r.dbsize()

    def 删除(self, key: str) -> int:
        """删除键，返回实际删除数量。"""
        return self.r.delete(key)

    def 查看value类型(self, key: str) -> str:
        """返回 Redis 类型名。"""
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
        """按参数顺序追加至列表尾，返回列表长度。"""
        return self.r.rpush(key, *value)

    def list添加头(self, key: str, *value: Any) -> int:
        """逐个压入表头，最后一个值将排在最前。"""
        return self.r.lpush(key, *value)

    def 获取list长度(self, key: str) -> int:
        """返回列表长度，键不存在时返回零。"""
        return self.r.llen(key)

    def list获取(
        self, key: str, index: int | None = None, start: int | None = None, end: int | None = None
    ) -> str | list[str] | None:
        """index 优先，否则按闭区间读取，未指定完整区间时读取全部。"""
        if index is not None:
            return self.r.lindex(key, index)
        if start is not None and end is not None:
            return self.r.lrange(key, start, end)
        return self.r.lrange(key, 0, -1)

    def list下标赋值(self, key: str, index: int, value: Any) -> bool:
        """按下标覆盖元素，索引从零开始。"""
        return self.r.lset(key, index, value)

    def list删除多个value(self, key: str, 数量: int, value: Any) -> int:
        """按数量删除匹配项，正数从表头，负数从表尾，零表示全部。"""
        return self.r.lrem(key, 数量, value)

    def list删除首(self, key: str) -> str | None:
        """返回并删除表头，空列表返回 None。"""
        return self.r.lpop(key)

    def list删除尾(self, key: str) -> str | None:
        """返回并删除表尾，空列表返回 None。"""
        return self.r.rpop(key)

    def list元素移动(self, srckey: str, dstkey: str) -> str | None:
        """移除源列表尾部的值并压入目标表头，返回被移动的值。"""
        return self.r.rpoplpush(srckey, dstkey)
