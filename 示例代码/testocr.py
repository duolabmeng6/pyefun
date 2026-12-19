"""向本机 PaddleOCR 服务提交图片。直接运行仅构造请求体。"""

from pathlib import Path

import requests

from pyefun.编码解码.base64编码解码 import base64编码


def 构造请求(文件地址: str | Path) -> dict[str, list[str]]:
    """把图片转成服务约定的 Base64 列表。"""
    return {"images": [base64编码(Path(文件地址).read_bytes())]}


def ocr(文件地址: str | Path, 服务地址: str = "http://127.0.0.1:8866/predict/ocr_system") -> str:
    """显式调用时上传指定图片，返回服务响应文本。"""
    响应 = requests.post(服务地址, json=构造请求(文件地址), timeout=15)
    响应.raise_for_status()
    return 响应.content.decode("utf-8")


if __name__ == "__main__":
    请求 = 构造请求(Path(__file__).with_name("test.png"))
    print("已编码图片数量", len(请求["images"]))
