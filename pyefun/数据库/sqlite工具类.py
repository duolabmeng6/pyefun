"""SQLite 查询与事务。"""

import sqlite3
from collections.abc import Mapping, Sequence
from os import PathLike
from typing import Any, Self


class sqlite工具类:
    """连接本地数据库或 :memory:，支持 with 结束事务并释放连接。"""

    def __init__(self, database: str | PathLike[str]) -> None:
        """打开 SQLite 连接。建议用 `with` 管理连接的生命周期。

        Args:
            database: 数据库文件路径。文件不存在时会尝试创建，传 `:memory:` 仅在当前连接中保存数据。

        Raises:
            OperationalError: 无法打开或创建指定的数据库文件。
        """
        self._connection = sqlite3.connect(database)

    @staticmethod
    def _dict_factory(cursor: sqlite3.Cursor, row: tuple) -> dict[str, Any]:
        """将列名映射到对应的值，重名时保留最后一列。"""
        return dict(zip((col[0] for col in cursor.description), row))

    def execute(
        self,
        sql: str,
        args: Sequence | Mapping[str, Any] = (),
        result_dict: bool = True,
        commit: bool = True,
    ) -> list:
        """执行一条 SQL 并取回所有结果，默认立即提交。

        在 `with` 块内使用 `commit=False` 时，正常退出会提交未完成的事务，因异常退出会回滚。

        Args:
            sql: 单条 SQL 语句。使用 `?` 或 `:名称` 绑定外部数据。
            args: 问号占位符按顺序传入值序列，命名占位符传入不含冒号的键值映射。
            result_dict: 为 True 时按列名返回字典，重复列名只保留最后一列。为 False 时按列顺序返回元组。
            commit: 是否在执行成功后提交整个事务。查询也会触发提交，多条语句要一起回滚时请都传 False。

        Returns:
            每行对应一个字典或元组。查询没有匹配行或语句不产生结果集时返回空列表。

        Raises:
            ProgrammingError: 连接已关闭，或绑定的参数数量与问号占位符数量不一致。
            OperationalError: SQL 语法有误，或引用的表不存在。
            IntegrityError: 写入违反唯一性等完整性约束。

        Examples:
            from pyefun.数据库 import SQLite数据库

            with SQLite数据库(":memory:") as 库:
                库.execute("CREATE TABLE 库存 (名称 TEXT, 数量 INTEGER)")
                库.execute("INSERT INTO 库存 VALUES (?, ?)", ("铅笔", 12))
                结果 = 库.execute("SELECT 数量 FROM 库存 WHERE 名称 = :商品", {"商品": "铅笔"})
                assert 结果 == [{"数量": 12}]
        """
        cursor = self._connection.cursor()
        try:
            cursor.row_factory = self._dict_factory if result_dict else None
            data = cursor.execute(sql, args).fetchall()
            if commit:
                self._connection.commit()
            return data
        finally:
            cursor.close()

    def 关闭(self) -> None:
        """关闭连接，未提交的更改不会保存。"""
        self._connection.close()

    def __enter__(self) -> Self:
        """返回当前连接包装对象供 with 块使用。"""
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        """完成提交或回滚并关闭连接，不吞掉原始异常。

        Args:
            exc_type: 由 `with` 传入的异常类型，正常退出时为 None。
            exc: 触发退出的异常实例，正常退出时为 None。
            tb: 异常的回溯对象，正常退出时为 None。
        """
        try:
            self._connection.__exit__(exc_type, exc, tb)
        finally:
            self.关闭()
