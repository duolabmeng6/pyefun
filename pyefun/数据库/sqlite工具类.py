"""SQLite 查询与事务。"""

import sqlite3
from collections.abc import Mapping, Sequence
from os import PathLike
from typing import Any, Self


class sqlite工具类:
    """连接本地数据库或 :memory:，支持 with 结束事务并释放连接。"""

    def __init__(self, database: str | PathLike[str]) -> None:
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
        """执行一条 SQL 并取回所有行，默认返回字典列表并立即提交。

        用问号或命名占位符绑定参数。result_dict=False 返回元组列表。
        需要多语句事务时，在 with 块内对每次写入都传 commit=False。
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
        """完成提交或回滚并关闭连接，不吞掉原始异常。"""
        try:
            self._connection.__exit__(exc_type, exc, tb)
        finally:
            self.关闭()
