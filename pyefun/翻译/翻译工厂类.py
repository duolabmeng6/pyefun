"""按名称注册与选择翻译适配器，注册时不会请求远程服务。"""

from typing import Protocol

import pyefun.翻译.DeepL as DeepL
import pyefun.翻译.彩云小译 as 彩云小译
import pyefun.翻译.必应免费 as 必应免费
import pyefun.翻译.搜狗免费 as 搜狗免费
import pyefun.翻译.有道 as 有道
import pyefun.翻译.火山 as 火山
import pyefun.翻译.百度 as 百度
import pyefun.翻译.腾讯 as 腾讯
import pyefun.翻译.阿里云 as 阿里云
import pyefun.翻译.阿里云免费 as 阿里云免费
from pyefun.翻译 import 爱词霸免费


class _翻译接口(Protocol):
    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None: ...


class 翻译工厂类:
    """维护翻译器实例，重复注册时覆盖旧值。"""

    def __init__(self) -> None:
        self.translators: dict[str, _翻译接口] = {}

    def 注册翻译模块(self, name: str, translator: _翻译接口) -> None:
        """以指定名称保存适配器实例。"""
        self.translators[name] = translator

    def 取翻译模块(self, name: str) -> _翻译接口 | None:
        """未注册时返回 None。"""
        return self.translators.get(name)

    def 列出翻译模块(self) -> list[str]:
        """按首次注册顺序列出名称。"""
        return list(self.translators.keys())


class 谷歌翻译类:
    """谷歌翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        raise NotImplementedError("谷歌翻译尚未接入")


class 百度翻译类:
    """百度翻译适配器。"""

    def __init__(self, app_id: str, secret_key: str) -> None:
        self.app_id = app_id
        self.secret_key = secret_key

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 百度.百度翻译(self.app_id, self.secret_key, 内容, 源语言=源语言, 目标语言=目标语言)


class 必应翻译类:
    """必应翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 必应免费.必应翻译(内容, 源语言=源语言, 目标语言=目标语言)


class 彩云小译翻译类:
    """彩云小译翻译适配器。"""

    def __init__(self, token: str) -> None:
        self.token = token

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 彩云小译.彩云小译翻译(self.token, 内容, 源语言=源语言, 目标语言=目标语言)


class 有道翻译类:
    """有道翻译适配器。"""

    def __init__(self, app_id: str, SecretAccessKey: str) -> None:
        self.app_id = app_id
        self.SecretAccessKey = SecretAccessKey

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 有道.有道翻译(
            self.app_id, self.SecretAccessKey, 内容, 源语言=源语言, 目标语言=目标语言
        )


class 火山翻译类:
    """火山翻译适配器。"""

    def __init__(self, AccessKeyID: str, SecretAccessKey: str) -> None:
        self.AccessKeyID = AccessKeyID
        self.SecretAccessKey = SecretAccessKey

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 火山.火山翻译(
            self.AccessKeyID, self.SecretAccessKey, 内容, 源语言=源语言, 目标语言=目标语言
        )


class 腾讯翻译类:
    """腾讯翻译适配器。"""

    def __init__(self, SecretId: str, SecretKey: str) -> None:
        self.SecretId = SecretId
        self.SecretKey = SecretKey

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 腾讯.腾讯翻译(self.SecretId, self.SecretKey, 内容, 源语言=源语言, 目标语言=目标语言)


class 阿里云翻译类:
    """阿里云翻译适配器。"""

    def __init__(self, AccessKeyID: str, AccessKeySecret: str) -> None:
        self.AccessKeyID = AccessKeyID
        self.AccessKeySecret = AccessKeySecret

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 阿里云.阿里云翻译(
            self.AccessKeyID, self.AccessKeySecret, 内容, 源语言=源语言, 目标语言=目标语言
        )


class 阿里云2翻译类:
    """阿里云2翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 阿里云免费.阿里云翻译2(内容, 源语言=源语言, 目标语言=目标语言)


class 搜狗翻译类:
    """搜狗翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 搜狗免费.搜狗翻译(内容, 源语言=源语言, 目标语言=目标语言)


class DeepL翻译类:
    """DeepL翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return DeepL.DeepL翻译(内容, 源语言=源语言, 目标语言=目标语言)


class 爱词霸翻译类:
    """爱词霸翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """请求指定语种的译文，失败行为由服务适配器决定。"""
        return 爱词霸免费.爱词霸翻译(内容, 源语言=源语言, 目标语言=目标语言)
