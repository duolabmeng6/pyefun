"""通过 OpenAI 官方 SDK 发起单轮和多轮对话。调用会发送内容并可能产生费用。"""

import os


def 聊天机器人(api_key: str, 聊天内容: str) -> str:
    """发送一次问题并返回去掉首尾空白的回复，不保留对话历史。

    Args:
        api_key: 由调用方提供的 OpenAI API 密钥。请通过安全配置读取。
        聊天内容: 本次发送给模型的问题，文本会传给外部服务。
    """
    bot = 机器人连续聊天(api_key)
    bot.max_tokens = 512
    return bot.发送消息(聊天内容).strip()


class 机器人连续聊天:
    """保存当前实例的系统提示与最近若干轮成功对话。"""

    def __init__(self, api_key: str) -> None:
        """创建独立会话，默认保留 20 轮问答。可用 `OPENAI_MODEL` 指定模型。

        Args:
            api_key: 由调用方提供的 OpenAI API 密钥。请通过安全配置读取。
        """
        self.api_key = api_key
        self.model_engine = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.max_tokens = 1024
        self.问答轮数 = 20
        self.清空对话()

    def 设定聊天内容(self, 聊天内容: str) -> None:
        """设置系统提示并丢弃之前的对话。

        Args:
            聊天内容: 用于后续所有问答的系统提示，例如规定回答语言与格式。
        """
        self.聊天内容 = 聊天内容
        self.问答列表 = [{"role": "system", "content": 聊天内容}]

    def 清空对话(self) -> None:
        """恢复默认系统提示并清空问答。"""
        self.设定聊天内容("你是AI.请直接回答.使用markdown格式回答.\n")

    def _获取机器人回答(self, 内容: list[dict[str, str]]) -> str:
        """以独立客户端发送消息，不修改全局密钥。"""
        from openai import OpenAI

        with OpenAI(api_key=self.api_key) as client:
            response = client.chat.completions.create(
                model=self.model_engine,
                messages=内容,
                max_completion_tokens=self.max_tokens,
            )
        return response.choices[0].message.content or ""

    def 发送消息(self, 问题: str) -> str:
        """向模型提问，成功后才写入本轮对话。问答轮数设为零时仅保留系统提示。

        Args:
            问题: 本轮用户消息，会连同系统提示及保留的历史问答发送给模型。

        Returns:
            第一条回复的正文。回复没有文本内容时返回空字符串。
        """
        input_message = {"role": "user", "content": 问题}
        answer = self._获取机器人回答([*self.问答列表, input_message])
        self.问答列表.extend([input_message, {"role": "assistant", "content": answer}])
        del self.问答列表[1 : max(1, len(self.问答列表) - 2 * max(self.问答轮数, 0))]
        return answer
