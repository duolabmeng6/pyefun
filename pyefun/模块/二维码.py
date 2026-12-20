"""二维码 PNG 生成与识别。识别还需要系统提供 zbar 动态库。

生成 PNG 可安装 qrcode 和 Pillow。识别已有图片需要 Pillow、pyzbar 和 zbar 动态库。
`pyefun[image]` 包含以上 Python 包。只生成二维码时无需安装识别组件。
"""

from io import BytesIO


def 二维码识别(图像字节集: bytes) -> str:
    """读取首个二维码的 UTF-8 文本。图片无效或识别失败返回空串。

    Args:
        图像字节集: 完整的图片文件字节，例如从 PNG 文件读出的内容。

    Raises:
        ImportError: 缺少 Pillow、pyzbar 或系统 zbar 库。
    """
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
    """返回 PNG 字节。默认采用 qrcode 的 M 级纠错，边框宽度以格子为单位。

    Args:
        编码数据: 要写入二维码的文本或原始字节。
        优化级别: 分段编码的最小长度，设为 0 关闭分段优化。
        纠错级别: qrcode 的纠错常量，0、1、2、3 依次对应 M、L、H、Q。
        格子像素数: 每个方格的边长，以像素计，必须为正。
        边框留白: 二维码四边各留多少个空白格，不能为负。

    Raises:
        DataOverflowError: 内容超出当前纠错级别可容纳的最大容量。
    """
    import qrcode

    qr = qrcode.QRCode(version=1, error_correction=纠错级别, box_size=格子像素数, border=边框留白)
    qr.add_data(编码数据, optimize=优化级别)
    qr.make()
    with BytesIO() as buffer:
        qr.make_image().save(buffer, format="PNG")
        return buffer.getvalue()
