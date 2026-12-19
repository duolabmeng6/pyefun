"""二维码 PNG 生成与识别。识别还需要系统提供 zbar 动态库。"""

from io import BytesIO


def 二维码识别(图像字节集: bytes) -> str:
    """读取首个二维码的 UTF-8 文本。图片无效或识别失败返回空串。"""
    from PIL import Image
    from pyzbar.pyzbar import ZBarSymbol, decode

    try:
        with Image.open(BytesIO(图像字节集)) as 图像:
            结果 = decode(图像, symbols=[ZBarSymbol.QRCODE])
        return 结果[0].data.decode() if 结果 else ""
    except (OSError, ValueError):
        return ""


def 二维码生成(
    编码数据: str | bytes,
    优化级别: int = 20,
    纠错级别: int = 0,
    格子像素数: int = 10,
    边框留白: int = 4,
) -> bytes:
    """返回 PNG 字节。默认采用 qrcode 的 M 级纠错，边框宽度以格子为单位。"""
    import qrcode

    qr = qrcode.QRCode(version=1, error_correction=纠错级别, box_size=格子像素数, border=边框留白)
    qr.add_data(编码数据, optimize=优化级别)
    qr.make()
    with BytesIO() as buffer:
        qr.make_image().save(buffer, format="PNG")
        return buffer.getvalue()
