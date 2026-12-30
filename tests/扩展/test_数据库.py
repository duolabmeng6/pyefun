"""SQLite 真连接以及 MySQL 和 Redis 客户端的离线验证。"""

import sqlite3
from unittest.mock import Mock

import pytest

from pyefun.数据库.sqlite工具类 import sqlite工具类


def test_sqlite读写与资源释放():
    with sqlite工具类(":memory:") as db:
        assert db.execute("create table people(id integer primary key, name text)") == []
        assert db.execute("insert into people(name) values (?) returning id", ["林'雪"]) == [
            {"id": 1}
        ]
        assert db.execute("select * from people where id=:id", {"id": 1}) == [
            {"id": 1, "name": "林'雪"}
        ]
        assert db.execute("select * from people", result_dict=False) == [(1, "林'雪")]
        with pytest.raises(sqlite3.OperationalError):
            db.execute("select * from absent")
        assert db.execute("select * from people where id=2") == []
    with pytest.raises(sqlite3.ProgrammingError):
        db.execute("select 1")


def test_sqlite每次查询只读一次列名且保留最后一个重名值(monkeypatch):
    读取次数 = 0

    class 游标(sqlite3.Cursor):
        @property
        def description(self):
            nonlocal 读取次数
            读取次数 += 1
            return super().description

    class 连接(sqlite3.Connection):
        def cursor(self):
            return super().cursor(游标)

    monkeypatch.setattr(sqlite3, "connect", 连接)
    with sqlite工具类(":memory:") as 库:
        查询 = (
            "select 1 as 标签, '春茶' as 标签 union all select 2, NULL union all select 3, '果汁'"
        )
        assert 库.execute(查询) == [{"标签": "春茶"}, {"标签": None}, {"标签": "果汁"}]
        assert 读取次数 == 1
        assert 库.execute("select 4 as 数量") == [{"数量": 4}]
        assert 读取次数 == 2
        assert 库.execute("select 5 as 价格 where 0") == []
        assert 库.execute(查询, result_dict=False) == [(1, "春茶"), (2, None), (3, "果汁")]
        assert 读取次数 == 2


def test_sqlite回滚(tmp_path):
    path = tmp_path / "示例.db"
    with pytest.raises(RuntimeError), sqlite工具类(path) as db:
        db.execute("create table t(value integer)")
        db.execute("insert into t values (3)", commit=False)
        raise RuntimeError
    with sqlite工具类(path) as db:
        assert db.execute("select * from t") == []


def test_mysql参数绑定及事务(monkeypatch):
    pymysql = pytest.importorskip("pymysql")
    from pyefun.数据库.mysql数据库 import 连接Mysql

    conn = Mock()
    monkeypatch.setattr(pymysql, "connect", Mock(return_value=conn))
    db = 连接Mysql("localhost", "user", "", "db", 3306)
    pymysql.connect.assert_called_once_with(
        host="localhost",
        port=3306,
        user="user",
        password="",
        database="db",
        charset="utf8",
        autocommit=True,
    )
    c = db.获取游标()
    cursor = conn.cursor.return_value
    c.执行SQL语句("select %s", ("中文",))
    cursor.execute.assert_called_once_with("select %s", ("中文",))
    c.增加记录("t", ["name"], [("O'Neil",)])
    cursor.executemany.assert_called_once_with(
        "INSERT INTO `t` (`name`) VALUES (%s)", [("O'Neil",)]
    )
    c.追加内容("t", "name", "你好", 条件="id=1")
    cursor.execute.assert_called_with(
        "UPDATE `t` SET `name` = CONCAT(%s,`name`) WHERE id=1", ("你好",)
    )
    c.查找记录_按时间范围("t", "ts", "2021", "2022", "%Y")
    assert cursor.execute.call_args.args[1] == ("%Y", "2021", "2022")
    开始, 结束 = "2026-12-31 23:59:58", "2027-01-01 00:00:00"
    c.查找记录_按时间范围("t", "ts", 开始, 结束)
    assert cursor.execute.call_args.args[1] == ("%Y-%m-%d %H:%i:%S", 开始, 结束)
    c.查找记录_指定日期("t", "ts", 开始)
    assert cursor.execute.call_args.args[1] == ("%Y-%m-%d %H:%i:%S", 开始)
    c.查找记录_指定日期("t", "ts", "December", 时间格式="%M")
    assert cursor.execute.call_args.args[1] == ("%M", "December")
    cursor.fetchone.return_value = {"count(*)": 3}
    assert c.查找记录_取记录数("t") == 3
    assert c.事务_开启() and c.事务_设置保留点("p") and c.事务_保留点回滚("p")
    assert db.事务_提交() and db.事务_回滚()
    assert c.关闭游标() and db.断开连接()


def test_redis队列(monkeypatch):
    redis = pytest.importorskip("redis")
    from pyefun.数据库.redis工具类 import Redis

    client = Mock()
    monkeypatch.setattr(redis, "Redis", Mock(return_value=client))
    r = Redis("localhost", 6379)
    r.添加value("word", "text", 过期时间秒=5)
    client.set.assert_called_once_with("word", "text", 5, None, None, None)
    r.list获取("list")
    client.lrange.assert_called_once_with("list", 0, -1)
    r.list获取("list", index=0)
    client.lindex.assert_called_once_with("list", 0)
    r.list获取("list", start=1, end=2)
    client.lrange.assert_called_with("list", 1, 2)


def test_redis命令映射():
    pytest.importorskip("redis")
    from pyefun.数据库.redis工具类 import Redis

    r = Redis.__new__(Redis)
    r.r = Mock()
    commands = [
        ("切片添加", "setrange", ("x", 0, "新")),
        ("追加值", "append", ("x", "新")),
        ("自增value", "incr", ("x", 2)),
        ("值增加", "incrby", ("x", 3)),
        ("自减value", "decr", ("x", 2)),
        ("值减少", "decrby", ("x", 3)),
        ("获取value", "get", ("x",)),
        ("获取多个value", "mget", (["x", "y"],)),
        ("获取并修改", "getset", ("x", "新")),
        ("切片获取", "getrange", ("x", 1, 3)),
        ("key是否存在", "exists", ("x",)),
        ("获取key存在时间", "ttl", ("x",)),
        ("设置key存在时间", "expire", ("x", 5)),
        ("移动key位置", "move", ("x", 3)),
        ("获取全部key", "keys", ()),
        ("获取key数量", "dbsize", ()),
        ("删除", "delete", ("x",)),
        ("查看value类型", "type", ("x",)),
        ("清空当前库", "flushdb", ()),
        ("清空全部数据", "flushall", ()),
        ("list添加尾", "rpush", ("x", "a", "b")),
        ("list添加头", "lpush", ("x", "a", "b")),
        ("获取list长度", "llen", ("x",)),
        ("list下标赋值", "lset", ("x", 1, "b")),
        ("list删除多个value", "lrem", ("x", 2, "b")),
        ("list删除首", "lpop", ("x",)),
        ("list删除尾", "rpop", ("x",)),
        ("list元素移动", "rpoplpush", ("x", "y")),
    ]
    for name, command, args in commands:
        proxy = getattr(r.r, command)
        assert getattr(r, name)(*args) is proxy.return_value
        proxy.assert_called_once_with(*args)
    assert r.切换数据库() is None


def test_mysql查询与游标():
    pytest.importorskip("pymysql")
    from pyefun.数据库.mysql数据库 import 数据库类, 游标类

    driver = Mock()
    c = 游标类(driver)
    assert c.取全部记录() is driver.fetchall.return_value
    assert c.取下一条记录() is driver.fetchone.return_value
    assert c.取多条记录(3) is driver.fetchmany.return_value
    driver.fetchmany.assert_called_once_with(3)
    c.移到指定位置(0)
    driver.scroll.assert_called_with(0, mode="absolute")
    c.移到相对位置(-1)
    driver.scroll.assert_called_with(-1, mode="relative")
    assert c.取当前指针位置() is driver.lastrowid
    c.查找记录_指定日期("t", "ts", "2024", "%Y")
    assert driver.execute.call_args.args[1] == ("%Y", "2024")
    driver.fetchone.return_value = (4,)
    assert c.查找记录_取记录数("t", "id=2") == 4
    assert c.查找记录_取记录数("t", "name='张'", True) == 4
    assert "like '%张%'" in driver.execute.call_args.args[0].lower()
    c.查找记录("t", "name", "name='张'", True, 3, "id desc")
    assert driver.execute.call_args.args[0].lower().endswith("order by id desc limit 3")
    c.查找记录("t", "name")
    assert driver.execute.call_args.args[0].lower() == "select name from t"
    c.查找记录("t", "name", "id=2")
    assert "where id=2" in driver.execute.call_args.args[0].lower()
    for fuzzy in (True, False):
        c.更新记录("t", "name='张'", "id=3", fuzzy)
        assert driver.execute.call_args.args[0].lower().startswith("update t set id=3 where ")
        c.删除记录("t", "name='张'", fuzzy)
        assert driver.execute.call_args.args[0].lower().startswith("delete from t where ")
    driver.fetchall.return_value = [("t",), ("t2",)]
    assert c.取全部表名("db") == ["t", "t2"]
    driver.description = [("id",), ("name",)]
    assert c.取全部字段名("t") == ["id", "name"]
    assert c.取全部字段名("t", False) == driver.description
    connection = Mock()
    db = 数据库类(connection)
    assert isinstance(db.获取游标(True), 游标类)
    assert db.是否在线()
    connection.ping.assert_called_once_with()
    connection.ping.side_effect = [ConnectionError, None]
    assert db.是否在线()
    connection.connect.assert_called_once_with()
    connection.ping.side_effect = ConnectionError
    assert not db.是否在线()


@pytest.mark.parametrize("名称", ["增加记录", "增加记录_批量"])
def test_空批次返回值与标注一致(名称):
    from typing import Literal, get_type_hints

    from pymysql.cursors import Cursor

    from pyefun.数据库.mysql数据库 import 游标类

    方法 = getattr(游标类(Cursor(None)), 名称)
    assert 方法("书目", ["编号"], []) is None
    assert get_type_hints(方法)["return"] == (int | None | Literal[False])
