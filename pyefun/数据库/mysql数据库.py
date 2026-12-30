"""通过 PyMySQL 读写 MySQL，需要 `pyefun[mysql]` 和可用的数据库服务。

事务需要数据库引擎支持。带异常处理装饰器的方法失败时返回 False，检查结果请用 `is False`，避免把零行当作失败。
"""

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
    """连接 MySQL 并选择默认数据库。

    Args:
        连接地址: MySQL 服务器的主机名或 IP 地址。
        用户名: 连接服务器的数据库用户。
        密码: 该用户的登录凭据，请从安全配置中读取。
        数据库名: 连接后默认使用的数据库。
        端口号: 服务器监听的端口，数字字符串会被转换为整数。
        自动提交: 是否自动提交每条语句。需要手动提交、回滚或使用保留点时传 False。
        编码: 连接使用的 MySQL 字符集。需要保存表情等四字节字符时可用 `utf8mb4`。

    Returns:
        可用于获取游标和管理事务的连接对象，连接失败返回 False。用完后请调用 `断开连接()`。
    """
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
        """包装已有的 PyMySQL 游标。

        Args:
            游标对象: 已打开的 PyMySQL 游标，例如 `Connection.cursor()` 的返回值。
        """
        self.__cursor = 游标对象

    @异常处理返回类型逻辑型
    def 关闭游标(self) -> bool:
        """释放游标资源。"""
        self.__cursor.close()
        return True

    @异常处理返回类型逻辑型
    def 取全部记录(self) -> Any:
        """读取当前结果集的剩余行。没有更多数据时返回空元组或空列表。"""
        return self.__cursor.fetchall()

    @异常处理返回类型逻辑型
    def 取下一条记录(self) -> Any:
        """读取下一行。没有更多数据时返回 None，执行失败返回 False。"""
        return self.__cursor.fetchone()

    @异常处理返回类型逻辑型
    def 取多条记录(self, 数量: int = 1) -> Any:
        """从当前位置连续读取一批记录。

        Args:
            数量: 本次最多读取的行数。剩余行数不足时只返回余下的记录。
        """
        return self.__cursor.fetchmany(数量)

    @异常处理返回类型逻辑型
    def 移到指定位置(self, 位置: int) -> None | Literal[False]:
        """定位到结果集中的指定行，成功返回 None，越界返回 False。

        Args:
            位置: 下一次读取的行号，从 0 开始。
        """
        return self.__cursor.scroll(位置, mode="absolute")

    @异常处理返回类型逻辑型
    def 移到相对位置(self, 位置: int) -> None | Literal[False]:
        """从当前行位置前后移动，成功返回 None，越界返回 False。

        Args:
            位置: 相对当前读取位置的行数。正数向后，负数向前。
        """
        return self.__cursor.scroll(位置, mode="relative")

    @异常处理返回类型逻辑型
    def 取当前指针位置(self) -> int | None | Literal[False]:
        """保留旧名称，实际返回最近一次自增 ID。"""
        return self.__cursor.lastrowid

    @异常处理返回类型逻辑型
    def 执行SQL语句(self, sql: str, 参数: Any = None) -> int | Literal[False]:
        """执行一条 SQL。请单独传入外部数据，让驱动绑定参数。

        Args:
            sql: 单条可信 SQL，数据值使用 `%s` 或 `%(名称)s` 占位。
            参数: 按占位符顺序传元组或列表，按名称绑定时传字典。仅有一个值时也可传单元素元组。

        Returns:
            驱动返回的行数，失败返回 False。查询结果需通过当前游标另行读取。
        """
        return self.__cursor.execute(sql, 参数)

    @异常处理返回类型逻辑型
    def 增加记录_批量(
        self, 表名: str, 字段名列表: list[str], 数据列表: list[tuple]
    ) -> int | None | Literal[False]:
        """按字段顺序绑定多行数据并返回影响行数。

        Args:
            表名: 要写入的单个表名。
            字段名列表: 按写入顺序列出的字段名，每项对应数据行中的一列。
            数据列表: 每个元组代表一行，值的个数和顺序要与字段名列表一致。

        Returns:
            成功时返回受影响的行数。空列表不会执行 SQL，PyMySQL 返回 `None`。
            执行失败时返回 `False`，用 `is False` 区分失败和影响零行。
        """
        字段 = ",".join((_标识符(x) for x in 字段名列表))
        占位 = ",".join(["%s"] * len(字段名列表))
        sql = f"INSERT INTO {_标识符(表名)} ({字段}) VALUES ({占位})"
        return self.__cursor.executemany(sql, 数据列表)

    @异常处理返回类型逻辑型
    def 增加记录(
        self, 表名: str, 字段名列表: list[str], 数据列表: list[tuple]
    ) -> int | None | Literal[False]:
        """使用与 `增加记录_批量` 相同的方式插入一行或多行。

        Args:
            表名: 要写入的单个表名。
            字段名列表: 按写入顺序列出的字段名，每项对应数据行中的一列。
            数据列表: 每个元组代表一行，值的个数和顺序要与字段名列表一致。

        Returns:
            成功时返回受影响的行数。空列表不会执行 SQL，PyMySQL 返回 `None`。
            执行失败时返回 `False`，用 `is False` 区分失败和影响零行。
        """
        return self.增加记录_批量(表名, 字段名列表, 数据列表)

    @异常处理返回类型逻辑型
    def 追加内容(
        self, 表名: str, 字段名: str, 加入的内容: Any, 加入位置: int = 0, 条件: str = ""
    ) -> int | Literal[False]:
        """在指定列的原值前后拼接内容。省略条件将修改所有行。

        Args:
            表名: 要更新的单个表名。
            字段名: 需要拼接文本的列名。
            加入的内容: 作为参数绑定的内容，传 None 会使拼接结果为 NULL。
            加入位置: 传 0 加在原值之前，非零加在原值之后。
            条件: 不含 `WHERE` 的可信筛选条件。省略会更新整张表。

        Returns:
            受影响的行数，执行失败返回 False。用 `is False` 区分失败和影响零行。
        """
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
        时间格式: str = "%Y-%m-%d %H:%i:%S",
    ) -> int | Literal[False]:
        """按 MySQL 会话时区格式化 Unix 秒时间戳，查找指定闭区间内的行。

        Args:
            表名: 要查询的单个表名。
            字段名: 保存 Unix 秒时间戳的列名。
            开始时间: 按指定格式书写的下界，包含该时刻。
            结束时间: 按相同格式书写的上界，包含该时刻。
            时间格式: 使用 MySQL 格式。`%i` 表示分钟，`%M` 表示月份名称。范围按格式化文本比较，请按年、月、日的顺序书写。

        Returns:
            查到的记录数。用同一游标的 `取全部记录()` 等方法读取数据。失败返回 False。
        """
        sql = f"SELECT * FROM {_标识符(表名)} WHERE FROM_UNIXTIME({_标识符(字段名)}, %s) BETWEEN %s AND %s"
        return self.__cursor.execute(sql, (时间格式, 开始时间, 结束时间))

    @异常处理返回类型逻辑型
    def 查找记录_指定日期(
        self, 表名: str, 字段名: str, 日期: str, 时间格式: str = "%Y-%m-%d %H:%i:%S"
    ) -> int | Literal[False]:
        """按 MySQL 会话时区格式化 Unix 秒时间戳，查找日期匹配的行。

        Args:
            表名: 要查询的单个表名。
            字段名: 保存 Unix 秒时间戳的列名。
            日期: 与格式化结果完全相等的文本。只按天查询时，时间格式请用 `%Y-%m-%d`。
            时间格式: 使用 MySQL 格式。`%i` 表示分钟，`%M` 表示月份名称。

        Returns:
            查到的记录数。用同一游标的 `取全部记录()` 等方法读取数据。失败返回 False。
        """
        sql = f"SELECT * FROM {_标识符(表名)} WHERE FROM_UNIXTIME({_标识符(字段名)}, %s) = %s"
        return self.__cursor.execute(sql, (时间格式, 日期))

    @异常处理返回类型逻辑型
    def 查找记录_取记录数(
        self, 表名: str, 查找条件: str = "", 模糊查找: bool = False
    ) -> int | Literal[False]:
        """统计满足可信 SQL 条件的行数，省略条件统计全表。

        Args:
            表名: 查询的表名，会直接拼接到 SQL，只能使用可信内容。
            查找条件: 不含 `WHERE` 的可信条件表达式。留空时匹配全部行。
            模糊查找: 是否把条件中的 `='文本'` 改为包含该文本的 `LIKE` 匹配。
        """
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
        """执行查询，将结果保留在当前游标中。

        Args:
            表名: 查询的表名，会直接拼接到 SQL，只能使用可信内容。
            字段名: 可信的选列片段，多个列名用逗号分隔，选取全部列用 `*`。
            查找条件: 不含 `WHERE` 的可信条件表达式。留空时匹配全部行。
            模糊查找: 是否把条件中的 `='文本'` 改为包含该文本的 `LIKE` 匹配。
            取出的数量: 最多返回的行数。传 0 不限制数量。
            排序: 不含 `ORDER BY` 的可信排序表达式，例如 `id DESC`。

        Returns:
            查到的记录数。用同一游标的 `取全部记录()` 等方法读取数据。失败返回 False。
        """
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
        """按可信 SQL 条件和赋值片段更新记录。

        Args:
            表名: 要修改的表名，直接写入 SQL，只能使用可信内容。
            更新条件: 不含 `WHERE` 的可信筛选条件。
            更新内容: 不含 `SET` 的可信赋值片段。外部数据应改用 `执行SQL语句` 绑定。
            模糊匹配: 是否把条件中的 `='文本'` 改为包含该文本的 `LIKE` 匹配。

        Returns:
            受影响的行数，执行失败返回 False。用 `is False` 区分失败和影响零行。
        """
        sql = f"update {表名} set {更新内容} where {_条件(更新条件, 模糊匹配)}"
        return self.__cursor.execute(sql)

    @异常处理返回类型逻辑型
    def 删除记录(self, 表名: str, 删除条件: str, 模糊匹配: bool = False) -> int | Literal[False]:
        """删除满足可信 SQL 条件的记录。

        Args:
            表名: 要删除记录的表名，直接写入 SQL，只能使用可信内容。
            删除条件: 不含 `WHERE` 的可信筛选条件。所有匹配行都会被删除。
            模糊匹配: 是否把条件中的 `='文本'` 改为包含该文本的 `LIKE` 匹配。

        Returns:
            受影响的行数，执行失败返回 False。用 `is False` 区分失败和影响零行。
        """
        sql = f"delete from {表名} where {_条件(删除条件, 模糊匹配)}"
        return self.__cursor.execute(sql)

    @异常处理返回类型逻辑型
    def 取全部表名(self, 库名: str) -> list[str] | Literal[False]:
        """列出指定数据库内的表名。执行失败返回 False。

        Args:
            库名: 要查看的数据库名称，直接拼接到 SQL，只能使用可信标识符。
        """
        sql = "show tables from " + 库名
        self.__cursor.execute(sql)
        return [
            next(iter(x.values())) if isinstance(x, dict) else x[0]
            for x in self.__cursor.fetchall()
        ]

    @异常处理返回类型逻辑型
    def 取全部字段名(self, 表名: str, 只取字段名: bool = True) -> Any:
        """读取列名或字段元数据，无需取回表中的记录。

        Args:
            表名: 查询的表名，会直接拼接到 SQL，只能使用可信内容。
            只取字段名: 传 True 只取列名，传 False 保留类型等完整的游标列描述。

        Returns:
            按列顺序返回字段名列表或游标的 `description`。失败返回 False。
        """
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
        """在当前事务中建立命名保留点。

        Args:
            保留点名称: 当前事务内的可信 SQL 标识符，再次使用同名保留点会替换原位置。
        """
        sql = "savepoint " + 保留点名称
        self.__cursor.execute(sql)
        return True

    @异常处理返回类型逻辑型
    def 事务_保留点回滚(self, 保留点名称: str) -> bool:
        """撤销指定保留点之后的修改，保持当前事务开启。

        Args:
            保留点名称: 当前事务中已创建的保留点名称。直接拼接到 SQL，只能使用可信标识符。
        """
        sql = "rollback to " + 保留点名称
        self.__cursor.execute(sql)
        return True


class 数据库类:
    """管理连接及事务，执行失败时装饰器返回 False。"""

    def __init__(self, 连接对象: Any) -> None:
        """包装已有的 PyMySQL 连接。

        Args:
            连接对象: 已建立的 PyMySQL 原生连接，通常由 `连接Mysql` 自动包装。
        """
        self.__dc = 连接对象

    @异常处理返回类型逻辑型
    def 获取游标(self, 返回字典类型: bool = False) -> 游标类 | Literal[False]:
        """创建查询游标。用完后请调用游标的 `关闭游标()`。

        Args:
            返回字典类型: 传 True 时每行使用列名作键，传 False 时沿用连接的默认游标。

        Returns:
            可用于执行 SQL 和逐行读取结果的游标对象。创建失败返回 False。
        """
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
        """提交当前事务，成功返回 True，失败返回 False。"""
        self.__dc.commit()
        return True

    @异常处理返回类型逻辑型
    def 事务_回滚(self) -> bool:
        """撤销当前事务中尚未提交的修改，成功返回 True，失败返回 False。"""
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
