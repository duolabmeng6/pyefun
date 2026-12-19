"""MySQL 扩展。带装饰器的方法异常时返回 False，事务需要数据库引擎支持。"""

from __future__ import annotations

import re
from typing import Any, Literal

import pymysql

from pyefun.核心支持库.公用函数 import 异常处理返回类型逻辑型


@异常处理返回类型逻辑型
def 连接Mysql(
    连接地址: str,
    用户名: str,
    密码: str,
    数据库名: str,
    端口号: int | str,
    自动提交: bool = True,
    编码: str = "utf8",
) -> 数据库类 | Literal[False]:
    """连接 MySQL，失败返回 False。使用保留点时请关闭自动提交。"""
    db = pymysql.connect(
        host=连接地址,
        port=int(端口号),
        user=用户名,
        password=密码,
        database=数据库名,
        charset=编码,
        autocommit=自动提交,
    )
    if db:
        return 数据库类(db)
    return False


def _标识符(name: str) -> str:
    """引用单个 SQL 标识符，处理嵌入的反引号和驱动的占位符。"""
    return "`" + name.replace("`", "``").replace("%", "%%") + "`"


def _条件(条件: str, 模糊匹配: bool) -> str:
    """兼容历史可信 SQL 片段中 ='文本' 的模糊查找写法。"""
    if not 模糊匹配:
        return 条件
    return re.sub(r"='([^']*)'", lambda m: f" like '%{m[1]}%'", 条件)


class 游标类:
    """包装 PyMySQL 游标。历史方法中的筛选、排序和更新片段必须来自可信代码。"""

    def __init__(self, 游标对象: Any) -> None:
        """传入连接Mysql后通过cursor获取的游标"""
        self.__cursor = 游标对象

    @异常处理返回类型逻辑型
    def 关闭游标(self) -> bool:
        """释放游标资源。"""
        self.__cursor.close()
        return True

    @异常处理返回类型逻辑型
    def 取全部记录(self) -> Any:
        """一次读取全部数据，如果管道内没有数据，则返回空元组或空列表"""
        return self.__cursor.fetchall()

    @异常处理返回类型逻辑型
    def 取下一条记录(self) -> Any:
        """一次一条数据"""
        return self.__cursor.fetchone()

    @异常处理返回类型逻辑型
    def 取多条记录(self, 数量: int = 1) -> Any:
        """一次多条数据，括号内填入要读取的数据条数。不填则为1条数据，如果读数超过实际条数，只显示实际条数"""
        return self.__cursor.fetchmany(数量)

    @异常处理返回类型逻辑型
    def 移到指定位置(self, 位置: int) -> None | Literal[False]:
        """首位为0。（第0位为第一条数据）"""
        return self.__cursor.scroll(位置, mode="absolute")

    @异常处理返回类型逻辑型
    def 移到相对位置(self, 位置: int) -> None | Literal[False]:
        """例：传入3则表示移到当前位置往后第三条记录的位置上"""
        return self.__cursor.scroll(位置, mode="relative")

    @异常处理返回类型逻辑型
    def 取当前指针位置(self) -> int | None | Literal[False]:
        """保留旧名称，实际返回最近一次自增 ID。"""
        return self.__cursor.lastrowid

    @异常处理返回类型逻辑型
    def 执行SQL语句(self, sql: str, 参数: Any = None) -> int | Literal[False]:
        """执行 SQL 并返回影响行数。用 %s 占位符与单独的参数绑定外部数据。"""
        return self.__cursor.execute(sql, 参数)

    @异常处理返回类型逻辑型
    def 增加记录_批量(
        self, 表名: str, 字段名列表: list[str], 数据列表: list[tuple]
    ) -> int | Literal[False]:
        """按字段顺序绑定多行数据并返回影响行数。"""
        字段 = ",".join((_标识符(x) for x in 字段名列表))
        占位 = ",".join(["%s"] * len(字段名列表))
        sql = f"INSERT INTO {_标识符(表名)} ({字段}) VALUES ({占位})"
        return self.__cursor.executemany(sql, 数据列表)

    @异常处理返回类型逻辑型
    def 增加记录(
        self, 表名: str, 字段名列表: list[str], 数据列表: list[tuple]
    ) -> int | Literal[False]:
        """按字段顺序插入行序列。"""
        return self.增加记录_批量(表名, 字段名列表, 数据列表)

    @异常处理返回类型逻辑型
    def 追加内容(
        self, 表名: str, 字段名: str, 加入的内容: Any, 加入位置: int = 0, 条件: str = ""
    ) -> int | Literal[False]:
        """0 在字段值前添加，否则追加。省略条件将修改所有行。"""
        条件 = " WHERE " + 条件.replace("%", "%%") if 条件 else ""
        column = _标识符(字段名)
        内容 = f"{column},%s" if 加入位置 else f"%s,{column}"
        sql = f"UPDATE {_标识符(表名)} SET {column} = CONCAT({内容}){条件}"
        return self.__cursor.execute(sql, (加入的内容,))

    @异常处理返回类型逻辑型
    def 查找记录_按时间范围(
        self,
        表名: str,
        字段名: str,
        开始时间: str,
        结束时间: str,
        时间格式: str = "%Y-%m-%d %H:%M:%S",
    ) -> int | Literal[False]:
        """查找 Unix 秒时间戳格式化后在指定闭区间内的记录。"""
        sql = f"SELECT * FROM {_标识符(表名)} WHERE FROM_UNIXTIME({_标识符(字段名)}, %s) BETWEEN %s AND %s"
        return self.__cursor.execute(sql, (时间格式, 开始时间, 结束时间))

    @异常处理返回类型逻辑型
    def 查找记录_指定日期(
        self, 表名: str, 字段名: str, 日期: str, 时间格式: str = "%Y-%m-%d %H:%M:%S"
    ) -> int | Literal[False]:
        """按格式化后的 Unix 秒时间戳查找匹配行。"""
        sql = f"SELECT * FROM {_标识符(表名)} WHERE FROM_UNIXTIME({_标识符(字段名)}, %s) = %s"
        return self.__cursor.execute(sql, (时间格式, 日期))

    @异常处理返回类型逻辑型
    def 查找记录_取记录数(
        self, 表名: str, 查找条件: str = "", 模糊查找: bool = False
    ) -> int | Literal[False]:
        """统计满足可信 SQL 条件的行数，省略条件统计全表。"""
        sql = f"select count(*) from {表名}"
        if 查找条件:
            sql += " where " + _条件(查找条件, 模糊查找)
        self.__cursor.execute(sql)
        row = self.__cursor.fetchone()
        return next(iter(row.values())) if isinstance(row, dict) else row[0]

    @异常处理返回类型逻辑型
    def 查找记录(
        self,
        表名: str,
        字段名: str,
        查找条件: str = "",
        模糊查找: bool = False,
        取出的数量: int = 0,
        排序: str = "",
    ) -> int | Literal[False]:
        """执行查询并返回记录数。字段、条件和排序是可信 SQL 片段。"""
        sql = f"select {字段名} from {表名}"
        if 查找条件:
            sql += " where " + _条件(查找条件, 模糊查找)
        if 排序:
            sql += " order by " + 排序
        if 取出的数量:
            sql += " limit " + str(int(取出的数量))
        return self.__cursor.execute(sql)

    @异常处理返回类型逻辑型
    def 更新记录(
        self, 表名: str, 更新条件: str, 更新内容: str, 模糊匹配: bool = False
    ) -> int | Literal[False]:
        """按可信 SQL 条件和赋值片段更新记录。"""
        sql = f"update {表名} set {更新内容} where {_条件(更新条件, 模糊匹配)}"
        return self.__cursor.execute(sql)

    @异常处理返回类型逻辑型
    def 删除记录(self, 表名: str, 删除条件: str, 模糊匹配: bool = False) -> int | Literal[False]:
        """删除满足可信 SQL 条件的记录。"""
        sql = f"delete from {表名} where {_条件(删除条件, 模糊匹配)}"
        return self.__cursor.execute(sql)

    @异常处理返回类型逻辑型
    def 取全部表名(self, 库名: str) -> list[str] | Literal[False]:
        """返回格式[表名,表名]"""
        sql = "show tables from " + 库名
        self.__cursor.execute(sql)
        return [
            next(iter(x.values())) if isinstance(x, dict) else x[0]
            for x in self.__cursor.fetchall()
        ]

    @异常处理返回类型逻辑型
    def 取全部字段名(self, 表名: str, 只取字段名: bool = True) -> Any:
        """默认返回格式[字段名,字段名...]"""
        sql = "select * from " + 表名 + " limit 0"
        self.__cursor.execute(sql)
        if 只取字段名:
            return [x[0] for x in self.__cursor.description]
        else:
            return self.__cursor.description

    @异常处理返回类型逻辑型
    def 事务_开启(self) -> bool:
        """启动事务。"""
        sql = "start transaction"
        self.__cursor.execute(sql)
        return True

    @异常处理返回类型逻辑型
    def 事务_设置保留点(self, 保留点名称: str) -> bool:
        """在当前事务中建立命名保留点。"""
        sql = "savepoint " + 保留点名称
        self.__cursor.execute(sql)
        return True

    @异常处理返回类型逻辑型
    def 事务_保留点回滚(self, 保留点名称: str) -> bool:
        """将当前事务回滚到命名保留点。"""
        sql = "rollback to " + 保留点名称
        self.__cursor.execute(sql)
        return True


class 数据库类:
    """管理连接及事务，执行失败时装饰器返回 False。"""

    def __init__(self, 连接对象: Any) -> None:
        """传入连接Mysql后返回的对象"""
        self.__dc = 连接对象

    @异常处理返回类型逻辑型
    def 获取游标(self, 返回字典类型: bool = False) -> 游标类 | Literal[False]:
        """将取回值以字典形式显示,默认为False"""
        if 返回字典类型:
            return 游标类(self.__dc.cursor(pymysql.cursors.DictCursor))
        else:
            return 游标类(self.__dc.cursor())

    @异常处理返回类型逻辑型
    def 断开连接(self) -> bool:
        """关闭数据库连接。"""
        self.__dc.close()
        return True

    @异常处理返回类型逻辑型
    def 事务_提交(self) -> bool:
        """执行成功返回True"""
        self.__dc.commit()
        return True

    @异常处理返回类型逻辑型
    def 事务_回滚(self) -> bool:
        """执行成功返回True"""
        self.__dc.rollback()
        return True

    def 是否在线(self) -> bool:
        """检查连接，失败时尝试重连一次。重连不会恢复旧事务。"""
        try:
            self.__dc.ping()
        except Exception:
            try:
                self.__dc.connect()
                self.__dc.ping()
            except Exception:
                return False
        return True
