"""由 scripts/check_dist.py 在各自独立的 wheel 环境执行，不依赖 pytest。"""

import json
import os
import sys
from importlib import import_module
from pathlib import Path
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


def 检查(组, 版本):
    import pyefun as ef

    assert Path(ef.__file__).resolve().is_relative_to(sys.prefix)
    assert ef.__version__ == 版本
    for 名称 in 依赖[组].split():
        import_module(名称)

    if 组 == "time":
        from pendulum import DateTime

        assert isinstance(ef.日期时间(0).datetime(), DateTime)
    elif 组 == "text":
        assert ef.文本_汉字转拼音("中国", "-") == "zhong-guo"
        assert ef.编码_检查(b"abc").lower() == "ascii"
    elif 组 == "config":
        assert ef.环境变量_从文本中解析("A=17\nB=ok")["A"] == "17"
    elif 组 == "excel":
        from pyefun.excel.excel_openpyxl2 import 表格

        工作簿 = 表格()
        工作簿.创建空白工作簿()
        工作簿.置内容(1, 1, "测试")
        工作簿.保存("样本.xlsx")
        工作簿.关闭()
        工作簿.读取_工作簿对象("样本.xlsx", 只读=True)
        assert 工作簿.取内容(1, 1) == "测试"
        工作簿.关闭()
    elif 组 == "orm":
        from pyefun.数据库.peeweeUtil import SqliteDatabase

        with SqliteDatabase(":memory:") as 数据库:
            assert 数据库.execute_sql("SELECT 17").fetchone() == (17,)
    elif 组 == "image":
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
    elif 组 == "ai":
        检查对话与图片()
    elif 组 == "translate" and sys.version_info >= (3, 11, 5):
        import_module("volcengine.base.Service")


def 仅离线(事件, 参数):
    if 事件 in {"socket.connect", "socket.sendto", "socket.getaddrinfo", "socket.bind"}:
        raise AssertionError(f"选装验证不应访问网络或启动服务器，收到 {事件}")


if __name__ == "__main__":
    sys.addaudithook(仅离线)
    os.environ["MPLBACKEND"] = "Agg"
    检查(*sys.argv[1:])
