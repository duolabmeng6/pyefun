"""通过 zmail 发送文本或 HTML 邮件。

需安装 `pyefun[mail]` 并在邮箱服务商处开通 SMTP。
"""


def 发送邮件(
    邮箱: str, 密码: str, 收件邮箱: str | list[str], 标题: str, 内容: str, 是否HTML: bool = False
) -> bool:
    """发送成功返回 True，连接或发送异常返回 False，不向控制台输出认证信息。

    Args:
        邮箱: 用来登录和发送邮件的完整邮箱地址。
        密码: 服务商要求的登录凭据或 SMTP 授权码，请从安全的配置源读取。
        收件邮箱: 一个收件地址，或多个收件地址组成的列表。
        标题: 收件箱中显示的邮件主题。
        内容: 要发送的正文，格式由 `是否HTML` 决定。
        是否HTML: 为 True 时将正文作为 HTML 发送，默认发送纯文本。

    Returns:
        发送接口未报告失败时返回 True，不能据此确认对方已收件。

    Raises:
        ModuleNotFoundError: 未安装 zmail，尚未尝试发送。
    """
    import zmail

    mail = {"subject": 标题, "content_html" if 是否HTML else "content_text": 内容}
    try:
        server = zmail.server(邮箱, 密码)
        return server.send_mail(收件邮箱, mail, timeout=15) is not False
    except Exception:
        return False
