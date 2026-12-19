"""通过 zmail 发送文本或 HTML 邮件。"""


def 发送邮件(
    邮箱: str, 密码: str, 收件邮箱: str | list[str], 标题: str, 内容: str, 是否HTML: bool = False
) -> bool:
    """发送成功返回 True，连接或发送异常返回 False，不向控制台输出认证信息。"""
    import zmail

    mail = {"subject": 标题, "content_html" if 是否HTML else "content_text": 内容}
    try:
        server = zmail.server(邮箱, 密码)
        return server.send_mail(收件邮箱, mail, timeout=15) is not False
    except Exception:
        return False
