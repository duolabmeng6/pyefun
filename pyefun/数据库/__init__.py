"""SQLite 使用标准库，其他驱动按需选装。保留同名子模块路径。"""

from .sqlite工具类 import sqlite工具类 as SQLite数据库

__all__ = ["SQLite数据库"]
