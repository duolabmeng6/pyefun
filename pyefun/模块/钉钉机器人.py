"""使用 DingtalkChatbot 发送消息。调用方负责提供并保管 Webhook 与密钥。"""

from __future__ import annotations


class 钉钉机器人:
    """支持普通机器人以及使用 secret 签名的机器人。"""

    def __init__(self, webhook: str, secret: str = "") -> None:
        from dingtalkchatbot.chatbot import DingtalkChatbot

        if not secret:
            self.机器人 = DingtalkChatbot(webhook)
        else:
            self.机器人 = DingtalkChatbot(webhook, secret=secret)

    def 发送文本消息(self, 消息内容: str) -> None:
        """发送纯文本消息。"""
        self.机器人.send_text(msg=消息内容)

    def 发送链接消息(self, 消息内容: str, 消息标题: str, 消息URL: str, 消息图片URL: str) -> None:
        """发送包含标题、图片和链接的消息。"""
        self.机器人.send_link(
            title=消息标题, text=消息内容, message_url=消息URL, pic_url=消息图片URL
        )

    def 发送markdown消息(self, 消息内容: str) -> None:
        """将内容作为 Markdown 消息发送。"""
        self.机器人.send_markdown(title="markdown", text=消息内容)

    def 发送图片消息(self, 图片网络地址: str) -> None:
        """发送图片地址。"""
        self.机器人.send_image(图片网络地址)

    def 整体跳转消息类型(self, 消息标题: str, 消息内容: str, 消息URL: str) -> None:
        """发送含“查看详情”按钮的操作卡片。"""
        from dingtalkchatbot.chatbot import ActionCard, CardItem

        按钮组 = [CardItem(title="查看详情", url=消息URL)]
        卡片 = ActionCard(
            title=消息标题, text=消息内容, btns=按钮组, btn_orientation=1, hide_avatar=1
        )
        self.机器人.send_action_card(卡片)
