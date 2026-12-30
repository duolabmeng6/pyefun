"""用本机 Docker 验证 mysql、redis 选装项。仅显式指定本文件时收集。"""

import secrets
import time

import pytest

pytestmark = pytest.mark.integration


def test_mysql事务与中文参数(临时容器):
    from pyefun.数据库.mysql数据库 import 连接Mysql

    密码 = secrets.token_hex(16)
    端口 = 临时容器(
        "mysql:8.4",
        3306,
        就绪命令=("mysqladmin", "ping", "--host=127.0.0.1", "--silent"),
        MYSQL_RANDOM_ROOT_PASSWORD="yes",
        MYSQL_DATABASE="pyefun",
        MYSQL_USER="pyefun",
        MYSQL_PASSWORD=密码,
    )
    db = 连接Mysql("127.0.0.1", "pyefun", 密码, "pyefun", 端口, 自动提交=False, 编码="utf8mb4")
    assert db and db.是否在线()
    try:
        c = db.获取游标(返回字典类型=True)
        assert c
        建表 = "CREATE TABLE 书目 (编号 INT PRIMARY KEY, 名称 VARCHAR(80), 数据 BLOB) ENGINE=InnoDB"
        assert c.执行SQL语句(建表) is not False
        assert c.事务_开启()
        书名 = "中文📚 O'Reilly 100%"
        数据 = b"\x00\xff"
        assert (
            c.增加记录_批量("书目", ["编号", "名称", "数据"], [(1, 书名, 数据), (2, "待删", None)])
            == 2
        )
        assert c.增加记录("书目", ["编号"], []) is None
        assert c.增加记录_批量("书目", ["编号"], []) is None
        for 字典模式 in (True, False):
            查询 = db.获取游标(返回字典类型=字典模式)
            assert 查询.查找记录("书目", "编号", 排序="编号 DESC") == 2
            预期 = [{"编号": 2}, {"编号": 1}] if 字典模式 else [(2,), (1,)]
            assert list(查询.取全部记录()) == 预期
            空结果 = 查询.查找记录("书目", "编号", "编号 > 2")
            assert type(空结果) is int and 空结果 == 0
            assert 查询.查找记录("不存在的表", "*") is False
            assert 查询.关闭游标()
        assert c.事务_设置保留点("before_update")
        assert c.更新记录("书目", "编号=1", "名称='修改中'") == 1
        assert c.事务_保留点回滚("before_update")
        assert c.追加内容("书目", "名称", "新版", 条件="编号=1") == 1
        assert c.删除记录("书目", "编号=2") == 1
        assert db.事务_提交()

        assert c.删除记录("书目", "编号=1") == 1
        assert db.事务_回滚()
        assert c.查找记录_取记录数("书目") == 1
        assert c.执行SQL语句("SELECT * FROM 书目 WHERE 名称=%s", ("新版" + 书名,)) == 1
        assert c.取下一条记录() == {"编号": 1, "名称": "新版" + 书名, "数据": 数据}
        assert c.执行SQL语句("INSERT INTO 书目 (编号) VALUES (1)") is False

        assert c.执行SQL语句("SET SESSION time_zone='+08:00', lc_time_names='en_US'") is not False
        assert c.执行SQL语句("CREATE TEMPORARY TABLE 借阅 (编号 INT, 借出 BIGINT)") is not False
        时刻 = ["2026-12-31 23:59:58", "2026-12-31 23:59:59", "2027-01-01 00:00:00"]
        for 编号, 时间 in enumerate(时刻):
            assert (
                c.执行SQL语句("INSERT INTO 借阅 VALUES (%s, UNIX_TIMESTAMP(%s))", (编号, 时间)) == 1
            )
        assert c.查找记录_按时间范围("借阅", "借出", 时刻[1], 时刻[2]) == 2
        assert sorted(行["编号"] for 行 in c.取全部记录()) == [1, 2]
        assert c.查找记录_指定日期("借阅", "借出", 时刻[1]) == 1
        assert c.取下一条记录()["编号"] == 1
        assert c.查找记录_指定日期("借阅", "借出", "2026-12-31", "%Y-%m-%d") == 2
        assert c.查找记录_指定日期("借阅", "借出", "December", 时间格式="%M") == 2
        assert c.关闭游标()
        assert db.断开连接()
        assert db.是否在线()
    finally:
        db.断开连接()


def test_redis读写与过期(临时容器):
    from pyefun.数据库.redis工具类 import Redis

    端口 = 临时容器("redis:7.4-alpine", 6379, 就绪命令=("redis-cli", "ping"))
    缓存 = Redis("127.0.0.1", 端口)
    try:
        assert 缓存.添加value("书名", "初版", nx=True)
        assert 缓存.添加value("书名", "重写", nx=True) is None
        assert 缓存.获取value("书名") == "初版"
        assert 缓存.添加value("书名", "新版📚", xx=True)
        assert 缓存.获取多个value(["书名", "未设置"]) == ["新版📚", None]
        assert 缓存.list添加尾("目录", "一级", "二级") == 2
        assert 缓存.list删除首("目录") == "一级"
        assert 缓存.list获取("目录") == ["二级"]
        assert 缓存.删除("目录") == 1

        assert 缓存.获取key存在时间("书名") == -1
        assert 缓存.设置key存在时间("书名", 1)
        截止 = time.monotonic() + 5
        while 缓存.key是否存在("书名") and time.monotonic() < 截止:
            time.sleep(0.05)
        assert 缓存.获取value("书名") is None
        assert 缓存.获取key存在时间("书名") == -2
    finally:
        缓存.r.connection_pool.disconnect()
