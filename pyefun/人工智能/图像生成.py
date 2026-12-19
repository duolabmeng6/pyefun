"""通过 OpenAI 官方 SDK 请求图片，使用前需确认模型可用性和费用。"""

import base64
import os
from pathlib import Path
from uuid import uuid4


def 图像生成(api_key: str, 描述: str, 清晰度: int = 256, 是否保存图片: bool = False) -> str:
    """返回图片地址，要求保存时写入当前目录并返回文件路径。

    清晰度为正方形边长。旧调用的 256 和 512 由 GPT Image 使用 1024 生成。
    若服务返回内联图片且不保存，则返回 data URL。

    Args:
        api_key: 由调用方提供的 OpenAI API 密钥。请通过安全配置读取。
        描述: 描述所需画面的提示词，会提交给外部服务。
        清晰度: 正方形图片的边长，单位为像素。具体支持的尺寸由模型决定。
        是否保存图片: 设为 `True` 时写入当前目录，使用随机文件名和 PNG 扩展名。

    Raises:
        ValueError: 服务未返回图片或首项缺少网址和内联数据。
    """
    from openai import OpenAI

    model = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1")
    size = 1024 if model.startswith("gpt-image") and 清晰度 in (256, 512) else 清晰度
    with OpenAI(api_key=api_key) as client:
        结果 = client.images.generate(model=model, prompt=描述, n=1, size=f"{size}x{size}")
    if not 结果.data:
        raise ValueError("图片服务未返回图片")
    image = 结果.data[0]
    if not image.url and not image.b64_json:
        raise ValueError("图片响应缺少网址和内联数据")
    if not 是否保存图片:
        return image.url or f"data:image/png;base64,{image.b64_json}"
    if image.b64_json:
        data = base64.b64decode(image.b64_json, validate=True)
    else:
        import requests

        with requests.get(image.url, timeout=30) as response:
            response.raise_for_status()
            data = response.content
    path = Path.cwd() / f"{uuid4().hex}.png"
    path.write_bytes(data)
    return str(path)
