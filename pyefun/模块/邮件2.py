"""使用标准库通过 QQ 邮箱的 SMTP 服务发送邮件。"""

import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path


def 发送QQ邮箱(
    发送邮箱号: str,
    接收邮箱号: str,
    授权码: str,
    邮件标题: str,
    邮件内容: str = "",
    邮件内容类型: str = "plain",
    附件文件: str | None = None,
) -> None:
    """通过 TLS 发送纯文本或 HTML 邮件，附件使用本地路径。失败时传播异常。"""
    邮件 = EmailMessage()
    邮件["Subject"] = 邮件标题
    邮件["From"] = 发送邮箱号
    邮件["To"] = 接收邮箱号
    邮件.set_content(邮件内容, subtype=邮件内容类型)
    if 附件文件:
        文件 = Path(附件文件)
        邮件.add_attachment(
            文件.read_bytes(), maintype="application", subtype="octet-stream", filename=文件.name
        )

    with smtplib.SMTP_SSL(
        "smtp.qq.com", 465, timeout=15, context=ssl.create_default_context()
    ) as smtp:
        smtp.login(发送邮箱号, 授权码)
        smtp.send_message(邮件)
