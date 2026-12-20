"""手动启动一次本机 Moto 服务，验证真实 boto3 的 HTTP 读写。只操作进程内模拟桶。"""

import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


def 检查(端点: str) -> None:
    from urllib.request import urlopen

    from pyefun.文件存储 import S3文件存储, 文件存储管理器

    桶名 = "pyefun-test"
    盘 = S3文件存储("test", "test", 端点, 桶名, "项目", 区域="us-east-1", 路径模式=True)
    客户端 = 盘.s3_client
    assert 客户端.meta.endpoint_url == 端点
    客户端.create_bucket(Bucket=桶名)
    with TemporaryDirectory() as 临时:
        文件 = Path(临时) / "样本.wav"
        文件.write_bytes(b"sample" * 400000)
        assert 盘.上传文件(文件, "上传/样本.wav")
        assert 盘.读取("上传/样本.wav") == 文件.read_bytes()
        副本 = 盘.下载文件("上传/样本.wav", Path(临时) / "下载.wav")
        assert 副本.read_bytes() == 文件.read_bytes()
        with 文件.open("rb") as 流:
            assert 盘.put("原流", 流)
            assert not 流.closed
    客户端.put_object(Bucket=桶名, Key="其他项目/不应出现", Body=b"outside")
    管理 = 文件存储管理器("s3").注册("s3", 盘)
    for 编号 in range(5):
        assert 管理.写入文本(f"资料/{编号}.txt", f"内容{编号}")
    assert 管理.写入("空文件", b"")
    assert 管理.读取("空文件") == b""
    assert 管理.列举("资料/") == [f"资料/{编号}.txt" for 编号 in range(5)]
    原件, 新件 = "资料/副本 #+%.txt", "归档/新 文件.txt"
    assert 管理.复制("资料/0.txt", 原件)
    地址 = 管理.取临时链接(原件, 60)
    assert 地址.startswith(端点 + "/")
    with urlopen(地址, timeout=5) as 响应:
        assert 响应.read().decode() == "内容0"
    assert 管理.移动(原件, 新件)
    assert not 管理.存在(原件) and 管理.存在(新件)
    assert 管理.读取文本(新件) == "内容0"
    assert 管理.取大小(新件) == len("内容0".encode())
    assert 管理.取MIME类型(新件) == "text/plain"
    桶内 = [
        项["Key"]
        for 页 in 客户端.get_paginator("list_objects_v2").paginate(Bucket=桶名)
        for 项 in 页["Contents"]
    ]
    assert sorted(桶内) == sorted(["其他项目/不应出现", *("项目/" + 键 for 键 in 管理.列举())])
    assert 管理.删除(新件) and not 管理.存在(新件)


if __name__ == "__main__":
    from moto.server import ThreadedMotoServer

    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    with patch.dict(
        os.environ,
        {
            "MOTO_S3_DEFAULT_MAX_KEYS": "2",
            "AWS_EC2_METADATA_DISABLED": "true",
            "AWS_CONFIG_FILE": os.devnull,
            "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
            "NO_PROXY": "127.0.0.1",
        },
        clear=True,
    ):
        服务 = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
        服务.start()
        try:
            _, 端口 = 服务.get_host_and_port()
            检查(f"http://127.0.0.1:{端口}")
        finally:
            服务.stop()
    print("S3 本地多页读写、移动和前缀隔离验证通过")
