"""由 scripts/check_dist.py 在各自独立的 wheel 环境执行，不依赖 pytest。"""

import doctest
import json
import os
import re
import shutil
import sys
from contextlib import chdir
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple
from unittest import TestCase
from unittest.mock import patch

# 基础安装不应带入这些包。在已选装的环境中，导入根包时也不应提前加载它们。
选装模块 = set(
    "selenium cv2 PIL numpy matplotlib qrcode pyzbar dotenv ujson pendulum pypinyin "
    "chardet imageio_ffmpeg openpyxl peewee oss2 boto3 qiniu voice_hub sherpa_onnx".split()
)

# 只导入无需桌面或用户配置的模块，另在专用任务里运行浏览器、模型和数据库。
依赖 = {
    "base": "",
    "pil": "PIL",
    "qr": "PIL qrcode",
    "qr-read": "PIL qrcode pyzbar.pyzbar",
    "selenium": "selenium pyefun.seleniumUtil",
    "time": "pendulum",
    "text": "pypinyin chardet",
    "config": "dotenv",
    "excel": "pyefun.excel.excel_openpyxl2 pyefun.excel.excel_xlwr xlutils PIL",
    "mysql": "pymysql pyefun.数据库.mysql数据库",
    "redis": "redis pyefun.数据库.redis工具类",
    "mongo": "mongoengine pyefun.数据库.mongo数据库",
    "orm": "pyefun.数据库.peeweeUtil",
    "image": "pyefun.图像处理.图像处理 pyefun.图像处理.图像处理PIL matplotlib pyzbar.pyzbar",
    "automation": "selenium pyefun.seleniumUtil pyefun.模块.自动化模块 pyperclip execjs",
    "ai": "openai pyefun.人工智能.aiserver pyefun.人工智能.markdown模块",
    "tts": "voice_hub pyefun.人工智能.语音合成",
    "asr": "sherpa_onnx pyefun.人工智能.语音识别",
    "ocr": "rapidocr_onnxruntime pyefun.人工智能.通用文字识别",
    "onnx": "onnxruntime cv2 pyefun.人工智能.ONNX分类模型推理",
    "video": "imageio_ffmpeg pyefun.ffmpeg.ffmpeg",
    "mail": "zmail dingtalkchatbot.chatbot pyefun.模块.邮件2 pyefun.模块.钉钉机器人",
    "tools": "gevent tqdm ubelt pyefun.模块.文件监控 apscheduler.schedulers.background",
    "devtools": "psutil icecream ubelt ujson pyefun.编译器.编译器",
    "cloud": "pyefun.阿里云SDK.fc.fc pyefun.阿里云SDK.oss.oss",
    "s3": "boto3 pyefun.文件存储.S3",
    "qiniu": "qiniu pyefun.文件存储.七牛",
    "translate": (
        "pyefun.翻译.翻译工厂类 pyttsx3 tencentcloud.common.common_client "
        "aliyunsdkalimt.request.v20181012.TranslateRequest"
    ),
}


根目录 = Path(__file__).resolve().parents[2]
文档 = [
    根目录 / "README.md",
    *sorted((根目录 / "docs" / "使用教程").glob("*.md")),
    根目录 / "docs" / "升级历史" / "第二代.md",
]
手册目录 = 根目录 / "docs" / "函数手册"


class 文档示例(NamedTuple):
    文件: Path
    行号: int
    语言: str
    源码: str

    @property
    def 安装组(self) -> str:
        """首行注释标明示例的选装组。没有标记的示例必须能在基础包运行。"""
        首行 = self.源码.partition("\n")[0]
        标记 = re.match(r"(?:>>> )?#.*?pyefun\[([^\]]+)\]", 首行)
        return 标记[1] if 标记 else "base"

    def 运行(self) -> dict | None:
        """独立运行代码块，返回 Python 示例的名称空间供边界测试调用。"""
        with TemporaryDirectory() as 目录, chdir(目录):
            if self.语言 == "pycon":
                示例 = doctest.DocTestParser().get_doctest(
                    self.源码, {}, self.文件.stem, str(self.文件), self.行号 - 1
                )
                assert 示例.examples
                doctest.DebugRunner().run(示例)
                return None
            命名空间 = {}
            exec(compile("\n" * (self.行号 - 1) + self.源码, str(self.文件), "exec"), 命名空间)
            return 命名空间


def 收集示例():
    """pytest 和独立安装检查共享同一批离线代码块。"""
    for 文件 in [*文档, *sorted(手册目录.glob("*.md"))]:
        正文 = 文件.read_text(encoding="utf-8")
        片段 = list(re.finditer(r"^```(python|pycon)\n(.*?)^```", 正文, re.M | re.S))
        if 文件 in 文档 or 文件.stem in {"函数总索引", "数据处理"}:
            assert 片段, f"{文件.name} 缺少可执行的示例"
        for 匹配 in 片段:
            行号 = 正文.count("\n", 0, 匹配.start(2)) + 1
            yield 文档示例(文件, 行号, *匹配.groups())


def 检查基础(ef):
    """在只安装基础依赖的环境验证星号导入、标准库路径和 HTTP 会话。"""
    from pyefun.人工智能 import 创建语音引擎
    from pyefun.数据处理 import 配置项
    from pyefun.数据库 import SQLite数据库
    from pyefun.文件 import 写到文件
    from pyefun.文件存储 import S3文件存储, 七牛文件存储

    assert not {名称 for 名称 in 选装模块 if find_spec(名称)}
    with TestCase().assertRaisesRegex(ModuleNotFoundError, r"pyefun\[tts\]"):
        创建语音引擎("智谱", "测试")
    with TestCase().assertRaisesRegex(ModuleNotFoundError, r"pyefun\[s3\]"):
        S3文件存储("id", "secret", "https://example.invalid", "sample")
    with TestCase().assertRaisesRegex(ModuleNotFoundError, r"pyefun\[qiniu\]"):
        七牛文件存储("id", "secret", "sample", "https://example.invalid")
    命名空间 = {}
    exec("from pyefun import *", 命名空间)
    assert all(命名空间[名称] is getattr(ef, 名称) for 名称 in ef.__all__)
    assert ef.取文本中间("甲A乙", 1, 2) == "A乙"
    assert ef.文本编码转换("中文".encode("gbk"), "gbk", "utf-8") == "中文".encode()
    assert ef.创建日期时间("2024-02-29").取日期() == "2024-02-29"
    assert ef.日期时间(0).到文本() == "1970-01-01 08:00:00"
    assert ef.日期时间("2024-01-31").增减日期时间(months=1).取日期() == "2024-02-29"
    assert [d.day for d in ef.时间迭代("2024-02-28", "2024-03-01").range("days")] == [28, 29, 1]
    for 语言, 月份 in (("zh", "二月"), ("en", "February")):
        ef.时间_设置语言包(语言)
        assert ef.日期时间("2024-02-29").到文本("MMMM") == 月份
    with TestCase().assertRaises(ValueError):
        ef.时间_设置语言包("fr")
    assert 写到文件("验证.json", {"值": 3})
    assert ef.json加载(ef.读入文本("验证.json")) == {"值": 3}
    assert 配置项("[商品]\n名称=图书").读配置项("商品", "名称") == "图书"
    with SQLite数据库(":memory:") as 数据库:
        assert 数据库.execute("SELECT 17 AS 数量") == [{"数量": 17}]
    with ef.eRequests() as 客户端:
        assert 客户端.req is not None
    if shutil.which("ffmpeg"):
        检查音频()
        检查视频()
    else:
        print("未安装系统 ffmpeg，跳过基础包音视频检查")


def 检查单项图像(组):
    from PIL import Image

    assert not any(find_spec(名称) for 名称 in ("numpy", "cv2", "matplotlib"))
    if 组 == "pil":
        from pyefun.图像处理 import 图像操作PIL类
        from pyefun.图像处理.图像处理函数 import 图片_修改尺寸

        assert find_spec("qrcode") is None
        图像操作PIL类().创建空白图片(30, 20).保存为文件("原图.png")
        图片_修改尺寸("原图.png", "缩略图.jpg", 15, 10)
        with Image.open("缩略图.jpg") as 图片:
            assert 图片.size == (15, 10)
        return

    from pyefun.模块.二维码 import 二维码生成, 二维码识别

    图片数据 = 二维码生成("中文测试")
    assert 图片数据.startswith(b"\x89PNG")
    if 组 == "qr-read":
        assert 二维码识别(图片数据) == "中文测试"
    else:
        assert find_spec("pyzbar") is None


def 检查对话与图片():
    """保留官方客户端的构造、参数校验与反序列化，仅在 HTTP 发送处返回本地样本。"""
    from pyefun.人工智能.ChatGPT import 聊天机器人
    from pyefun.人工智能.图像生成 import 图像生成

    try:
        import httpx2 as http
    except ModuleNotFoundError:
        import httpx as http

    def 本地响应(self, request, **kwargs):
        消息 = json.loads(request.content)
        if request.url.path.endswith("/chat/completions"):
            assert 消息["max_completion_tokens"] == 512
            assert 消息["messages"][-1]["content"] == "测试"
            结果 = {"choices": [{"message": {"role": "assistant", "content": " 正常 "}}]}
        else:
            assert request.url.path.endswith("/images/generations")
            assert 消息["size"] == "1024x1024"
            结果 = {"data": [{"url": "https://example.invalid/test.png"}]}
        return http.Response(200, request=request, json=结果)

    with patch.object(http.Client, "send", 本地响应):
        assert 聊天机器人("offline", "测试") == "正常"
        assert 图像生成("offline", "测试") == "https://example.invalid/test.png"


def 检查腾讯翻译():
    """用已安装的腾讯云 SDK 组装真实请求，只在发送前替换网络响应。"""
    import requests

    from pyefun.翻译.翻译工厂类 import 腾讯翻译类

    原文 = "订单 05 + 2 件 📦"

    def 本地响应(self, 请求, **参数):
        assert 请求.url.startswith("https://tmt.tencentcloudapi.com/")
        assert 请求.headers["X-TC-Action"] == "TextTranslate"
        assert 请求.headers["X-TC-Version"] == "2018-03-21"
        assert 请求.headers["X-TC-Region"] == "ap-guangzhou"
        assert json.loads(请求.body) == {
            "SourceText": 原文,
            "Source": "zh",
            "Target": "en",
            "ProjectId": 0,
        }
        响应 = requests.Response()
        响应.status_code = 200
        响应.headers["Content-Type"] = "application/json"
        响应._content = b'{"Response":{"TargetText":"Order 05 + 2 items","RequestId":"local"}}'
        return 响应

    with patch.object(requests.Session, "send", 本地响应):
        assert 腾讯翻译类("local", "sample").翻译(原文, "zh", "en") == "Order 05 + 2 items"


def 检查工具():
    from pyefun.模块.缓存工具 import 缓存, 缓存标记
    from pyefun.模块.通用实用函数 import 运行命令

    assert 运行命令([sys.executable, "-I", "-c", "print(123)"]).strip() == "123"
    数据 = 缓存(缓存目录="本地", 信息级别=0)
    数据.保存(1)
    数据.保存(2, cfgstr="v2")
    产物 = Path("样本.txt")
    产物.write_text("完成", encoding="utf-8")
    标记 = 缓存标记(缓存目录="本地", 信息级别=0)
    标记.保存标记("v2", product=str(产物))
    assert 标记.检查标记("v2") is False
    产物.unlink()
    assert 标记.检查标记("v2") == "missing_products"
    assert 数据.读入() == 1 and 数据.读入("v2") == 2


def 检查对象下载():
    import oss2

    from pyefun.阿里云SDK.oss import 初始化Bucket

    桶 = 初始化Bucket(oss2.AnonymousAuth(), "https://example.invalid", "test-bucket")
    目标 = Path("对象.bin")
    目标.write_bytes(b"old")
    缺失 = oss2.exceptions.NoSuchKey(404, {}, b"", {})
    with patch.object(桶, "get_object", side_effect=缺失):
        with TestCase().assertRaises(oss2.exceptions.NoSuchKey):
            桶.下载文件("missing", str(目标))
    assert 目标.read_bytes() == b"old"


def 检查OSS存储():
    """在 HTTP 发送边界替换响应，保留真实的 SDK 请求构造与 XML 解析。"""
    from io import BytesIO
    from time import time
    from urllib.parse import parse_qs, unquote, urlsplit

    import requests

    示例 = [片段.运行() for 片段 in 收集示例() if 片段.安装组 == "cloud"]
    创建 = next(环境["创建归档盘"] for 环境 in 示例 if "创建归档盘" in 环境)
    盘 = 创建("id", "secret", "https://example.invalid", "test-bucket")
    生成前 = int(time())
    链接 = urlsplit(盘.取临时链接("文 件#1+%.txt", 60))
    assert 链接.hostname == "test-bucket.example.invalid"
    assert unquote(链接.path) == "/归档/文 件#1+%.txt" and not 链接.fragment
    签名 = parse_qs(链接.query)
    assert "Signature" in 签名 and 生成前 + 60 <= int(签名["Expires"][0]) <= int(time()) + 60
    操作 = []

    def 发送(请求, **参数):
        地址 = urlsplit(请求.url)
        路径 = unquote(地址.path)
        assert 地址.hostname == "test-bucket.example.invalid"
        操作.append((请求.method, 路径))
        响应 = requests.Response()
        响应.status_code = 200
        正文 = b""
        if 路径 == "/":
            查询 = parse_qs(地址.query)
            assert 查询["prefix"] == ["归档/"]
            首次 = "marker" not in 查询
            if not 首次:
                assert 查询["marker"] == ["next"]
            正文 = (
                f"<ListBucketResult><IsTruncated>{str(首次).lower()}</IsTruncated>"
                f"<NextMarker>next</NextMarker><Contents><Key>归档/{'a' if 首次 else 'b'}</Key>"
                "<LastModified>2020-01-01T00:00:00.000Z</LastModified><ETag>x</ETag>"
                "<Type>Normal</Type><Size>2</Size><StorageClass>Standard</StorageClass>"
                "</Contents></ListBucketResult>"
            ).encode()
        elif 路径 == "/归档/音频.wav" and 请求.method == "PUT":
            assert 请求.body.read() == b"wave"
        elif 请求.method == "PUT" and "x-oss-copy-source" in 请求.headers:
            assert unquote(请求.headers["x-oss-copy-source"]) == "/test-bucket/归档/原 件"
            正文 = b"<CopyObjectResult><ETag>x</ETag></CopyObjectResult>"
        elif 请求.method in ("HEAD", "GET"):
            正文 = b"ok"
            响应.headers["Content-Type"] = "text/plain"
        elif 请求.method == "DELETE":
            响应.status_code = 204
        响应.headers["Content-Length"] = str(len(正文))
        响应.raw = BytesIO(正文)
        return 响应

    with patch.object(requests.Session, "send", side_effect=发送):
        Path("语音.wav").write_bytes(b"wave")
        assert 盘.上传文件("语音.wav", "音频.wav")
        assert 盘.写入("原 件", b"ok")
        assert 盘.读取("原 件") == b"ok"
        assert 盘.下载文件("原 件", "OSS下载.bin").read_bytes() == b"ok"
        assert 盘.取大小("原 件") == 2 and 盘.取MIME类型("原 件") == "text/plain"
        assert 盘.列举() == ["a", "b"]
        assert 盘.移动("原 件", "归档/新件")
    assert 操作 == [
        ("PUT", "/归档/音频.wav"),
        ("PUT", "/归档/原 件"),
        ("GET", "/归档/原 件"),
        ("GET", "/归档/原 件"),
        ("HEAD", "/归档/原 件"),
        ("HEAD", "/归档/原 件"),
        ("GET", "/"),
        ("GET", "/"),
        ("PUT", "/归档/归档/新件"),
        ("DELETE", "/归档/原 件"),
    ]


def 检查S3存储():
    """校验 boto3 的请求参数，不访问云端或本地服务。"""
    from io import BytesIO
    from urllib.parse import parse_qs, unquote, urlsplit

    from botocore.stub import Stubber

    示例 = [片段.运行() for 片段 in 收集示例() if 片段.安装组 == "s3"]
    创建 = next(环境["创建备份盘"] for 环境 in 示例 if "创建备份盘" in 环境)
    with patch.dict(
        os.environ,
        {
            "AWS_CONFIG_FILE": os.devnull,
            "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
            "AWS_EC2_METADATA_DISABLED": "true",
        },
        clear=True,
    ):
        盘 = 创建("test", "test", "https://example.invalid", "test-bucket", "us-east-1")
    链接 = urlsplit(盘.取临时链接("文 件#1+%.txt"))
    assert 链接.hostname == "example.invalid"
    assert unquote(链接.path) == "/test-bucket/备份/文 件#1+%.txt" and not 链接.fragment
    签名 = parse_qs(链接.query)
    assert 签名["X-Amz-Expires"] == ["300"] and "X-Amz-Signature" in 签名
    桶 = {"Bucket": "test-bucket"}
    源 = {**桶, "Key": "备份/源.txt"}
    目标 = {**桶, "Key": "备份/新件.txt"}
    with Stubber(盘.s3_client) as 请求:
        请求.add_response(
            "put_object", {"ETag": "x"}, {**源, "Body": b"ok", "ContentType": "text/plain"}
        )
        for _ in range(2):
            请求.add_response("get_object", {"Body": BytesIO(b"ok"), "ContentLength": 2}, 源)
        请求.add_response("head_object", {"ContentLength": 2, "ContentType": "text/plain"}, 源)
        请求.add_response(
            "list_objects_v2",
            {
                "Contents": [{"Key": "备份/源.txt"}],
                "IsTruncated": True,
                "NextContinuationToken": "next",
            },
            {**桶, "Prefix": "备份/"},
        )
        请求.add_response(
            "list_objects_v2",
            {
                "Contents": [{"Key": "备份/b"}],
                "IsTruncated": False,
            },
            {**桶, "Prefix": "备份/", "ContinuationToken": "next"},
        )
        请求.add_response(
            "copy_object", {"CopyObjectResult": {"ETag": "ok"}}, {**目标, "CopySource": 源}
        )
        请求.add_response("delete_object", {"ResponseMetadata": {"HTTPStatusCode": 204}}, 源)
        请求.add_client_error("head_object", "404", http_status_code=404, expected_params=源)
        assert 盘.写入文本("源.txt", "ok")
        assert 盘.下载文件("源.txt", "S3下载.bin").read_bytes() == b"ok"
        assert 盘.读取文本("源.txt") == "ok" and 盘.取大小("源.txt") == 2
        assert 盘.列举() == ["b", "源.txt"]
        assert 盘.移动("源.txt", "新件.txt")
        assert not 盘.存在("源.txt")
        请求.assert_no_pending_responses()


def 检查七牛存储():
    """提供本地的区域信息和 HTTP 响应，实际执行上传表单、私有地址和分页处理。"""
    from time import time
    from urllib.parse import parse_qs, unquote, urlsplit

    import requests
    from qiniu.http.endpoint import Endpoint
    from qiniu.http.region import Region, ServiceName
    from qiniu.utils import entry, urlsafe_base64_encode

    示例 = [片段.运行() for 片段 in 收集示例() if 片段.安装组 == "qiniu"]
    创建 = next(环境["创建素材盘"] for 环境 in 示例 if "创建素材盘" in 环境)
    盘 = 创建("test", "test", "bucket", "cdn.example.invalid")
    区域 = Region(
        services={
            服务: [Endpoint("api.example.invalid")]
            for 服务 in (ServiceName.UP, ServiceName.RS, ServiceName.RSF)
        }
    )
    盘.bucket.regions = 盘._上传器.regions = [区域]
    文件名 = "报告 #1+%.txt"
    完整键 = "素材/" + 文件名
    生成前 = int(time())
    链接 = urlsplit(盘.取临时链接(文件名, 90))
    assert 链接.hostname == "cdn.example.invalid" and unquote(链接.path) == "/" + 完整键
    签名 = parse_qs(链接.query)
    assert "token" in 签名 and 生成前 + 90 <= int(签名["e"][0]) <= int(time()) + 90
    源, 目标 = entry("bucket", 完整键), entry("bucket", "素材/已读")
    操作 = []
    分片路径 = f"/buckets/bucket/objects/{urlsafe_base64_encode('素材/视频.mp4')}/uploads"
    分片 = {}

    def 发送(请求, **参数):
        地址 = urlsplit(请求.url)
        assert 地址.scheme == "https"
        查询 = parse_qs(地址.query)
        路径 = unquote(地址.path)
        响应 = requests.Response()
        响应.url = "https://example.invalid/"
        响应.status_code = 200
        响应.headers["X-Reqid"] = "test"
        响应.headers["Content-Type"] = "application/json"
        结果 = {}
        if 地址.hostname == "cdn.example.invalid":
            assert 参数["stream"] is True
            assert 路径 == "/" + 完整键
            assert "token" in 查询 and "e" in 查询
            结果 = b"ok"
        elif 路径 == 分片路径:
            结果 = {"uploadId": "upload", "expireAt": 4102444800}
        elif 路径.startswith(分片路径 + "/upload/"):
            编号 = int(路径.rsplit("/", 1)[1])
            assert 请求.method == "PUT"
            分片[编号] = int(请求.headers["Content-Length"])
            结果 = {"etag": str(编号)}
        elif 路径 == 分片路径 + "/upload":
            assert [项["partNumber"] for 项 in json.loads(请求.body)["parts"]] == [1, 2, 3]
            结果 = {"key": "素材/视频.mp4", "hash": "ok"}
        elif 路径 == "/":
            assert b'name="file"' in 请求.body
            键 = "素材/空" if "素材/空".encode() in 请求.body else 完整键
            assert 键.encode() in 请求.body
            结果 = {"key": 键, "hash": "ok"}
        elif 路径 == "/stat/" + 源:
            结果 = {"fsize": 2, "mimeType": "text/plain"}
        elif 路径 == "/list":
            assert 查询["prefix"] == ["素材/"]
            if 查询.get("marker") == ["next"]:
                结果 = {"items": [{"key": "素材/b"}]}
            else:
                结果 = {"items": [{"key": "素材/a"}], "marker": "next"}
        else:
            assert 路径 in {f"/copy/{源}/{目标}/force/true", f"/delete/{源}"}
        操作.append(路径)
        响应._content = 结果 if isinstance(结果, bytes) else json.dumps(结果).encode()
        响应._content_consumed = True
        return 响应

    with patch.object(requests.Session, "send", side_effect=发送):
        assert 盘.写入("空", b"") and 盘.写入文本(文件名, "ok")
        with open("视频.mp4", "wb") as 文件:
            文件.truncate(9 * 1024**2)
        assert 盘.上传文件("视频.mp4", "视频.mp4")
        assert 分片 == {1: 4 * 1024**2, 2: 4 * 1024**2, 3: 1024**2}
        assert 盘.读取文本(文件名) == "ok"
        assert 盘.下载文件(文件名, "七牛下载.bin").read_bytes() == b"ok"
        assert 盘.取MIME类型(文件名) == "text/plain"
        assert 盘.列举() == ["a", "b"]
        assert 盘.移动(文件名, "已读")
    assert 操作[-2:] == [f"/copy/{源}/{目标}/force/true", f"/delete/{源}"]


def 检查下载中断():
    import requests

    from pyefun.seleniumUtil.seleniumUtil import 下载文件

    def 中断(chunk_size):
        yield b"new"
        raise requests.exceptions.ChunkedEncodingError()

    目标 = Path("下载.bin")
    目标.write_bytes(b"old")
    with patch.object(requests, "get") as 请求:
        请求.return_value.__enter__.return_value.iter_content.side_effect = 中断
        assert 下载文件("https://example.invalid/file", 目标) is None
    assert 目标.read_bytes() == b"old"


def 检查音频():
    import wave

    from pyefun.ffmpeg import 音频_转换格式
    from pyefun.ffmpeg.ffmpeg import 音频_截取

    with wave.open("input.wav", "wb") as 文件:
        文件.setparams((1, 2, 8000, 0, "NONE", ""))
        文件.writeframes(bytes(16000))
    音频_截取("input.wav", "0", "0.5", "output.wav")
    with wave.open("output.wav", "rb") as 输出:
        assert 输出.getnframes() == 4000
    无损 = 音频_转换格式("output.wav", "无损 音频.flac")
    assert 无损.is_absolute() and 无损.read_bytes().startswith(b"fLaC")
    还原 = 音频_转换格式(无损, "还原.wav")
    with wave.open(str(还原), "rb") as 输出:
        assert 输出.getnframes() == 4000 and 输出.getframerate() == 8000


def 检查视频():
    from struct import unpack

    from pyefun.ffmpeg import 视频_截图, 视频_调整尺寸, 视频_转换格式
    from pyefun.ffmpeg.ffmpeg import _转码

    _转码("-v", "error", "-f", "lavfi", "-i", "testsrc2=s=96x48:d=1:r=10", "样片.mp4")
    成片 = 视频_转换格式("样片.mp4", "转换.mp4")
    缩小 = 视频_调整尺寸(成片, "缩小.mp4", 宽度=64)
    截图 = 视频_截图(缩小, "预览.png", 时间=0.5)
    数据 = 截图.read_bytes()
    assert 数据.startswith(b"\x89PNG") and unpack(">II", 数据[16:24]) == (64, 32)


def 检查工作簿():
    from datetime import datetime, timezone
    from zipfile import ZipFile

    from PIL import Image

    from pyefun.excel import Excel
    from pyefun.excel.excel_openpyxl2 import 表格

    Image.new("RGB", (8, 5), "red").save("插图.png")
    工作簿 = 表格()
    工作簿.创建空白工作簿()
    工作簿.置内容(1, 1, "测试")
    工作簿.置图片("B2", 图片路径="插图.png")
    工作簿.保存("样本.xlsx")
    工作簿.置内容(1, 2, datetime(2024, 1, 1, tzinfo=timezone.utc))
    with TestCase().assertRaises(TypeError):
        工作簿.保存("样本.xlsx")
    工作簿.关闭()
    工作簿.读取_工作簿对象("样本.xlsx", 只读=True)
    assert 工作簿.取内容(1, 1) == "测试"
    工作簿.关闭()

    # 缺少 Pillow 时，openpyxl 可能正常保存文字却丢弃原有插图。
    编辑 = Excel()
    编辑.打开Excel("样本.xlsx")
    编辑.置内容(1, 1, "修改")
    编辑.保存("另存.xlsx")
    编辑.关闭()
    with ZipFile("另存.xlsx") as 文件:
        with 文件.open("xl/media/image1.png") as 流, Image.open(流) as 图片:
            assert 图片.size == (8, 5) and 图片.getpixel((0, 0)) == (255, 0, 0)


def 检查语音合成():
    from unittest.mock import Mock

    from voice_hub import SpeakerNotFoundError

    from pyefun.人工智能 import 创建语音客户端, 创建语音引擎, 文字转语音

    for 厂商 in ("阿里云", "CosyVoice", "小米", "智谱", "MiniMax"):
        assert callable(创建语音引擎(厂商, "测试").speak)
    引擎 = 创建语音引擎("智谱", "测试")
    请求接口 = Mock(return_value=b"offline-audio")
    # PyPI 0.2.0 和随后的上游主分支使用不同的传输接口。
    if hasattr(引擎, "api"):
        引擎.api.speech = 请求接口
    else:
        引擎.transport.synthesize = 请求接口
    客户端 = 创建语音客户端({"旁白": 引擎, "播报": 引擎}, 默认音色="播报")
    assert 客户端.default_name == "播报"
    assert 文字转语音("你好", 引擎=客户端, speed=1.1) == b"offline-audio"
    if hasattr(引擎, "api"):
        请求 = 请求接口.call_args.args[0]
    else:
        请求 = 请求接口.call_args.kwargs["request"].to_payload()
    assert 请求["input"] == "你好" and 请求["speed"] == 1.1
    路径 = 文字转语音("第二句", "播报.wav", 引擎=客户端, 音色="旁白")
    assert 路径.read_bytes() == b"offline-audio"
    with TestCase().assertRaises(SpeakerNotFoundError):
        文字转语音("未注册", 引擎=客户端, 音色="缺失")
    assert 请求接口.call_count == 2
    示例 = [片段.运行() for 片段 in 收集示例() if 片段.安装组 == "tts"]
    旁白 = next(环境 for 环境 in 示例 if "合成旁白" in 环境)
    with patch.dict(旁白, {"创建语音引擎": Mock(return_value=引擎)}):
        assert 旁白["合成旁白"]("欢迎", "旁白.wav", "测试").read_bytes() == b"offline-audio"
    提示 = next(环境["合成提示"] for 环境 in 示例 if "合成提示" in 环境)
    assert 提示(Mock(), 引擎) == b"offline-audio"


def 检查语音识别():
    """用 SDK 的实际方法签名验证每个模型。带真实模型的测试另见 check_语音.py。"""
    import wave
    from types import SimpleNamespace

    from sherpa_onnx import OfflineRecognizer

    from pyefun.人工智能 import 取语音模型列表, 离线语音识别, 语音转字幕
    from pyefun.人工智能._语音模型 import _预设
    from pyefun.文件存储 import 本地文件存储

    with wave.open("样本.wav", "wb") as 录音:
        录音.setparams((1, 2, 16000, 0, "NONE", ""))
        录音.writeframes(b"\x00\x02" * 16000)
    for 项 in 取语音模型列表():
        模型 = 项["模型"]
        目录 = Path(项["目录名"])
        配置 = _预设[模型]
        for 名称 in 配置.文件:
            路径 = 目录 / 名称
            路径.parent.mkdir(parents=True, exist_ok=True)
            路径.write_bytes(b"mock")
        入口 = f"from_{配置.引擎}"
        with patch.object(OfflineRecognizer, 入口, autospec=True) as 工厂:
            流 = 工厂.return_value.create_stream.return_value
            流.result = SimpleNamespace(text="你好")
            assert (
                语音转字幕("样本.wav", ".", 模型=模型)
                == "1\n00:00:00,000 --> 00:00:01,000\n你好\n\n"
            )
            工厂.assert_called_once()
            工厂.return_value.decode_stream.assert_called_once_with(流)
            if 模型 == "fireredasr2":
                流.set_option.assert_called_once_with("max_token_per_second", "16")
            else:
                流.set_option.assert_not_called()

    示例 = [片段.运行() for 片段 in 收集示例() if 片段.安装组 == "asr"]
    归档 = next(环境["归档课程字幕"] for 环境 in 示例 if "归档课程字幕" in 环境)
    assert 本地文件存储("课程").上传文件("样本.wav", "第一讲.wav")
    来源 = 本地文件存储("课程", 只读=True)
    目标 = 本地文件存储("资料库")
    with patch.object(OfflineRecognizer, "from_paraformer", autospec=True) as 工厂:
        流 = 工厂.return_value.create_stream.return_value
        流.result = SimpleNamespace(text="你好")
        识别器 = 离线语音识别(".")
        assert 归档(识别器, 来源, 目标, "第一讲") == "字幕/第一讲.srt"
        原件 = 目标.读取文本("字幕/第一讲.srt")
        assert 原件 == "1\n00:00:00,000 --> 00:00:01,000\n你好\n\n"
        流.result = SimpleNamespace(text="")
        with TestCase().assertRaises(ValueError):
            归档(识别器, 来源, 目标, "第一讲")
        assert 目标.读取文本("字幕/第一讲.srt") == 原件
        assert 来源.列举() == ["第一讲.wav"]


def 检查(组, 版本):
    import pyefun as ef

    assert Path(ef.__file__).resolve().is_relative_to(sys.prefix)
    assert ef.__version__ == 版本
    assert not 选装模块.intersection(sys.modules)
    for 名称 in 依赖[组].split():
        import_module(名称)

    if 组 == "base":
        检查基础(ef)
        print(版本, "独立安装验证通过")
    elif 组 in ("pil", "qr", "qr-read"):
        检查单项图像(组)
    elif 组 == "time":
        from pendulum import DateTime, Interval

        assert isinstance(ef.日期时间(0).datetime(), DateTime)
        ef.时间_设置语言包("fr")
        assert ef.日期时间("2024-02-29").到文本("MMMM") == "février"
        区间 = ef.时间迭代("2024-02-28", "2024-03-01")
        assert isinstance(区间, Interval)
        assert [日期.day for 日期 in 区间.range("days")] == [28, 29, 1]
        for 步长 in (0, -1):
            with TestCase().assertRaises(ValueError):
                next(区间.range("days", 步长))
    elif 组 == "text":
        assert ef.文本_汉字转拼音("中国", "-") == "zhong-guo"
        assert ef.编码_检查(b"abc").lower() == "ascii"
    elif 组 == "config":
        assert ef.环境变量_从文本中解析("A=17\nB=ok")["A"] == "17"
    elif 组 == "excel":
        检查工作簿()
    elif 组 == "mysql":
        from pymysql.cursors import Cursor

        from pyefun.数据库.mysql数据库 import 游标类

        游标 = 游标类(Cursor(None))
        assert 游标.增加记录_批量("书", ["书名"], []) is None
    elif 组 == "redis":
        from pyefun.数据库.redis工具类 import Redis

        客户端 = Redis("127.0.0.1", 6379)
        with patch.object(客户端.r, "execute_command", return_value=True) as 命令:
            assert 客户端.添加value("书名", "初版", 过期时间秒=20, nx=True)
            assert 命令.call_args.args[:3] == ("SET", "书名", "初版")
            assert {"NX", "EX", 20}.issubset(命令.call_args.args)
    elif 组 == "mongo":
        from pyefun.数据库 import mongo数据库 as mongo

        class 记录(mongo.EmbeddedDocument):
            书名 = mongo.StringField(required=True)

        样本 = 记录(书名="初版")
        样本.validate()
        assert 样本.to_mongo()["书名"] == "初版"
    elif 组 == "orm":
        from pyefun.数据库.peeweeUtil import SqliteDatabase

        with SqliteDatabase(":memory:") as 数据库:
            assert 数据库.execute_sql("SELECT 17").fetchone() == (17,)
    elif 组 == "image":
        from PIL import Image

        from pyefun.图像处理 import 图像操作PIL类, 图像操作类
        from pyefun.模块.二维码 import 二维码生成, 二维码识别

        字形 = set()
        for 字 in ("甲", "乙"):
            图 = 图像操作PIL类().创建空白图片(80, 40)
            参照 = 图.绘制文本(字, 4, 3, font_size=24).img
            对照 = 图像操作类().创建空白图片(80, 40).绘制文本汉字(字, 4, 3, font_size=24).到PIL()
            assert 参照.tobytes() == 对照.tobytes()
            字形.add(参照.tobytes())
        assert len(字形) == 2
        assert 二维码识别(二维码生成("中文测试")) == "中文测试"
        图.保存为文件("旧图.jpg")
        with TestCase().assertRaises(OSError):
            图像操作PIL类(Image.new("RGBA", (5, 5))).保存为文件("旧图.jpg")
        with Image.open("旧图.jpg") as 旧图:
            assert 旧图.size == (80, 40)
    elif 组 == "ai":
        检查对话与图片()
    elif 组 == "tts":
        检查语音合成()
    elif 组 == "asr":
        检查语音识别()
    elif 组 in ("automation", "selenium"):
        if 组 == "selenium":
            assert not any(find_spec(名称) for 名称 in ("PIL", "pyautogui", "pygetwindow"))
        检查下载中断()
    elif 组 == "cloud":
        检查对象下载()
        检查OSS存储()
    elif 组 == "s3":
        检查S3存储()
    elif 组 == "qiniu":
        检查七牛存储()
    elif 组 == "tools":
        检查工具()
    elif 组 == "video":
        # 即使本机装了 FFmpeg，也要验证选装包提供的备用转码程序。
        with patch.dict(os.environ, {"PATH": "", "IMAGEIO_FFMPEG_EXE": ""}):
            检查音频()
            检查视频()
    elif 组 == "ocr":
        from PIL import Image

        from pyefun.人工智能.通用文字识别 import 通用文字识别获取文字

        Image.new("RGB", (160, 60), "white").save("空白.png")
        assert 通用文字识别获取文字("空白.png") == ""
    elif 组 == "onnx":
        import numpy as np

        from pyefun.人工智能.ONNX分类模型推理 import 输入图像预处理

        结果 = 输入图像预处理(np.zeros((3, 224, 224), dtype=np.uint8))
        assert 结果.shape == (1, 3, 224, 224) and 结果.dtype == np.float32
    elif 组 == "mail":
        from pyefun.模块.钉钉机器人 import 钉钉机器人

        客户端 = 钉钉机器人("https://example.invalid")
        with patch.object(客户端.机器人, "send_text") as 发送:
            客户端.发送文本消息("离线样本")
            发送.assert_called_once_with(msg="离线样本")
    elif 组 == "devtools":
        from pyefun.编译器.编译器 import 取python执行路径, 取python版本

        assert 取python执行路径() == sys.executable
        assert 取python版本() == f"Python {sys.version.split()[0]}"
    elif 组 == "translate":
        from pyefun.翻译.翻译工厂类 import 必应翻译类, 翻译工厂类

        if sys.version_info >= (3, 11, 5):
            import_module("volcengine.base.Service")
        工厂 = 翻译工厂类()
        译者 = 必应翻译类()
        工厂.注册翻译模块("样本", 译者)
        assert 工厂.取翻译模块("样本") is 译者
        检查腾讯翻译()
    else:
        raise AssertionError(f"待补充选装组的离线调用 {组}")


def 仅离线(事件, 参数):
    if 事件 in {"socket.connect", "socket.sendto", "socket.getaddrinfo", "socket.bind"}:
        raise AssertionError(f"选装验证不应访问网络或启动服务器，收到 {事件}")


if __name__ == "__main__":
    sys.addaudithook(仅离线)
    os.environ["MPLBACKEND"] = "Agg"
    组名, 版本号 = sys.argv[1:]
    with TemporaryDirectory() as 临时, chdir(临时):
        检查(组名, 版本号)
        用例 = [示例 for 示例 in 收集示例() if 示例.安装组 == 组名]
        for 示例 in 用例:
            示例.运行()
        if 用例:
            print(f"{组名} 已验证 {len(用例)} 段文档示例")
