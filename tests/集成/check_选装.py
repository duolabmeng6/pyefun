"""由 scripts/check_dist.py 在各自独立的 wheel 环境执行，不依赖 pytest。"""

import json
import os
import sys
from contextlib import chdir
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

# 只导入无需桌面或用户配置的模块，另在专用任务里运行浏览器、模型和数据库。
依赖 = {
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
    "ocr": "rapidocr_onnxruntime pyefun.人工智能.通用文字识别",
    "onnx": "onnxruntime cv2 pyefun.人工智能.ONNX分类模型推理",
    "video": "imageio_ffmpeg pyefun.ffmpeg.ffmpeg",
    "mail": "zmail dingtalkchatbot.chatbot pyefun.模块.邮件2 pyefun.模块.钉钉机器人",
    "tools": "gevent tqdm ubelt pyefun.模块.文件监控 apscheduler.schedulers.background",
    "devtools": "psutil icecream ubelt ujson pyefun.编译器.编译器",
    "cloud": "pyefun.阿里云SDK.fc.fc pyefun.阿里云SDK.oss.oss",
    "translate": (
        "pyefun.翻译.翻译工厂类 pyttsx3 tencentcloud.tmt.v20180321.tmt_client "
        "aliyunsdkalimt.request.v20181012.TranslateRequest"
    ),
}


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

    from pyefun.ffmpeg.ffmpeg import 音频_截取

    with wave.open("input.wav", "wb") as 文件:
        文件.setparams((1, 2, 8000, 0, "NONE", ""))
        文件.writeframes(bytes(16000))
    音频_截取("input.wav", "0", "0.5", "output.wav")
    with wave.open("output.wav", "rb") as 输出:
        assert 输出.getnframes() == 4000


def 检查(组, 版本):
    import pyefun as ef

    assert Path(ef.__file__).resolve().is_relative_to(sys.prefix)
    assert ef.__version__ == 版本
    for 名称 in 依赖[组].split():
        import_module(名称)

    if 组 == "time":
        from pendulum import DateTime

        assert isinstance(ef.日期时间(0).datetime(), DateTime)
        区间 = ef.时间迭代("2024-02-28", "2024-03-01")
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
        from datetime import datetime, timezone

        from pyefun.excel.excel_openpyxl2 import 表格

        工作簿 = 表格()
        工作簿.创建空白工作簿()
        工作簿.置内容(1, 1, "测试")
        工作簿.保存("样本.xlsx")
        工作簿.置内容(1, 2, datetime(2024, 1, 1, tzinfo=timezone.utc))
        with TestCase().assertRaises(TypeError):
            工作簿.保存("样本.xlsx")
        工作簿.关闭()
        工作簿.读取_工作簿对象("样本.xlsx", 只读=True)
        assert 工作簿.取内容(1, 1) == "测试"
        工作簿.关闭()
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
    elif 组 == "automation":
        检查下载中断()
    elif 组 == "cloud":
        检查对象下载()
    elif 组 == "tools":
        检查工具()
    elif 组 == "video":
        # 即使本机装了 FFmpeg，也要验证选装包提供的备用转码程序。
        with patch.dict(os.environ, {"PATH": "", "IMAGEIO_FFMPEG_EXE": ""}):
            检查音频()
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
    else:
        raise AssertionError(f"待补充选装组的离线调用 {组}")


def 仅离线(事件, 参数):
    if 事件 in {"socket.connect", "socket.sendto", "socket.getaddrinfo", "socket.bind"}:
        raise AssertionError(f"选装验证不应访问网络或启动服务器，收到 {事件}")


if __name__ == "__main__":
    sys.addaudithook(仅离线)
    os.environ["MPLBACKEND"] = "Agg"
    with TemporaryDirectory() as 临时, chdir(临时):
        检查(*sys.argv[1:])
