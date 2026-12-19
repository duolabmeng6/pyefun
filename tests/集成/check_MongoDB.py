"""通过 PyEfun 的 MongoEngine 入口在一次性 MongoDB 实例上验证中文文档。"""

import pytest

from pyefun.数据库 import mongo数据库 as mongo


@pytest.mark.integration
def test_MongoDB增删改查和唯一索引(临时容器):
    端口 = 临时容器("mongo:8.0", 27017)
    别名 = "pyefun_mongo_test"

    class 图书(mongo.Document):
        meta = {"db_alias": 别名, "collection": "books"}
        编号 = mongo.StringField(required=True, unique=True)
        书名 = mongo.StringField(required=True)

    客户端 = mongo.connect(
        "pyefun_test",
        alias=别名,
        host="127.0.0.1",
        port=端口,
        directConnection=True,
        serverSelectionTimeoutMS=30000,
        uuidRepresentation="standard",
    )
    try:
        客户端.admin.command("ping")
        记录 = 图书(编号="甲", 书名="初版").save()
        assert 图书.objects.get(编号="甲").书名 == "初版"
        with pytest.raises(mongo.NotUniqueError):
            图书(编号="甲", 书名="重复").save()
        assert 图书.objects(编号="甲").update_one(set__书名="第二版") == 1
        assert 记录.reload().书名 == "第二版"
        记录.delete()
        assert 图书.objects.count() == 0
    finally:
        mongo.disconnect(别名)
    with pytest.raises(mongo.ConnectionFailure):
        mongo.get_connection(别名)
