"""使用 DingtalkChatbot 发送消息。调用方负责提供并保管 Webhook 与密钥。

需安装 `pyefun[mail]`。各发送方法均不返回服务端的投递状态。
"""

from __future__ import annotations


class 钉钉机器人:
    """支持普通机器人以及使用 secret 签名的机器人。"""

    def __init__(self, webhook: str, secret: str = "") -> None:
        """按群机器人的安全设置创建发送客户端。

        Args:
            webhook: 群机器人提供的完整 Webhook 地址，请妥善保管。
            secret: 启用加签时使用的密钥。空字符串表示不加签。
        """
        from dingtalkchatbot.chatbot import DingtalkChatbot

        if not secret:
            self.机器人 = DingtalkChatbot(webhook)
        else:
            self.机器人 = DingtalkChatbot(webhook, secret=secret)

    def 发送文本消息(self, 消息内容: str) -> None:
        """发送纯文本消息。

        Args:
            消息内容: 向群内发送的纯文本正文。
        """
        self.机器人.send_text(msg=消息内容)

    def 发送链接消息(self, 消息内容: str, 消息标题: str, 消息URL: str, 消息图片URL: str) -> None:
        """发送包含标题、图片和链接的消息。

        Args:
            消息内容: 链接预览的摘要文本。
            消息标题: 链接卡片上方显示的标题。
            消息URL: 点击链接后打开的目标地址。
            消息图片URL: 链接预览图的网络地址。
        """
        self.机器人.send_link(
            title=消息标题, text=消息内容, message_url=消息URL, pic_url=消息图片URL
        )

    def 发送markdown消息(self, 消息内容: str) -> None:
        """将内容作为 Markdown 消息发送。

        Args:
            消息内容: 按钉钉支持的 Markdown 语法编写的正文。通知标题固定为 `markdown`。
        """
        self.机器人.send_markdown(title="markdown", text=消息内容)

    def 发送图片消息(self, 图片网络地址: str) -> None:
        """发送图片地址。

        Args:
            图片网络地址: 接收者可访问的图片 URL，本地路径不会自动上传。
        """
        self.机器人.send_image(图片网络地址)

    def 整体跳转消息类型(self, 消息标题: str, 消息内容: str, 消息URL: str) -> None:
        """发送含“查看详情”按钮的操作卡片。

        Args:
            消息标题: 操作卡片的标题。
            消息内容: 卡片正文，可使用钉钉支持的 Markdown。
            消息URL: 点击“查看详情”后要打开的地址。
        """
        from dingtalkchatbot.chatbot import ActionCard, CardItem

        按钮组 = [CardItem(title="查看详情", url=消息URL)]
        卡片 = ActionCard(
            title=消息标题, text=消息内容, btns=按钮组, btn_orientation=1, hide_avatar=1
        )
        self.机器人.send_action_card(卡片)
