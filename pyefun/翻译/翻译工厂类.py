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
    """按名称管理翻译器。注册和查询都不会发送原文，调用翻译方法才会访问服务。

    Examples:
        from pyefun.翻译.翻译工厂类 import 翻译工厂类, 必应翻译类

        工厂 = 翻译工厂类()
        译者 = 必应翻译类()
        工厂.注册翻译模块("中文", 译者)
        assert 工厂.取翻译模块("中文") is 译者
        assert 工厂.取翻译模块("未配置") is None
    """

    def __init__(self) -> None:
        self.translators: dict[str, _翻译接口] = {}

    def 注册翻译模块(self, name: str, translator: _翻译接口) -> None:
        """以指定名称保存适配器实例。

        Args:
            name: 自定义名称，后续通过此名称查找。重名时替换原实例。
            translator: 提供 `翻译(内容, 源语言, 目标语言)` 方法的实例。
        """
        self.translators[name] = translator

    def 取翻译模块(self, name: str) -> _翻译接口 | None:
        """查找已注册的翻译器，名称不存在时返回 `None`。

        Args:
            name: 注册时使用的名称，须完全匹配。
        """
        return self.translators.get(name)

    def 列出翻译模块(self) -> list[str]:
        """按首次注册顺序列出名称。"""
        return list(self.translators.keys())


class 谷歌翻译类:
    """保留旧版谷歌翻译的调用入口，目前尚未接入服务。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """此方法尚未实现，调用时总是抛出异常。

        Args:
            内容: 为兼容旧调用保留的原文。当前实现不会发送请求。
            源语言: 保留的原文语言代码。
            目标语言: 保留的译文语言代码。

        Raises:
            NotImplementedError: 当前版本尚未接入谷歌翻译。
        """
        raise NotImplementedError("谷歌翻译尚未接入")


class 百度翻译类:
    """百度翻译适配器。"""

    def __init__(self, app_id: str, secret_key: str) -> None:
        """保存百度翻译凭据。创建实例时不会发送请求。

        Args:
            app_id: 百度翻译开放平台的应用 ID。
            secret_key: 该应用对应的密钥。
        """
        self.app_id = app_id
        self.secret_key = secret_key

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `百度翻译` 翻译一段文本。

        Args:
            内容: 要发送给百度的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            返回第一段译文，请求或响应解析失败时返回 `None`。
        """
        return 百度.百度翻译(self.app_id, self.secret_key, 内容, 源语言=源语言, 目标语言=目标语言)


class 必应翻译类:
    """使用必应网页接口的翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `必应翻译` 翻译一段文本。

        Args:
            内容: 要发送给必应的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码，例如简体中文用 `zh-CHS`。

        Returns:
            返回第一条译文，未取得翻译服务授权时抛出 `ValueError`。
        """
        return 必应免费.必应翻译(内容, 源语言=源语言, 目标语言=目标语言)


class 彩云小译翻译类:
    """彩云小译翻译适配器。"""

    def __init__(self, token: str) -> None:
        """保存彩云小译翻译凭据。创建实例时不会发送请求。

        Args:
            token: 彩云小译颁发的令牌，直接传入令牌本身。
        """
        self.token = token

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `彩云小译翻译` 翻译一段文本。

        Args:
            内容: 要发送给彩云小译的原文。
            源语言: 原文的语言代码，例如 `en`。传 `auto` 时由服务识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            返回首条译文，请求或响应解析失败时返回 `None`。
        """
        return 彩云小译.彩云小译翻译(self.token, 内容, 源语言=源语言, 目标语言=目标语言)


class 有道翻译类:
    """有道翻译适配器。"""

    def __init__(self, app_id: str, SecretAccessKey: str) -> None:
        """保存有道翻译凭据。创建实例时不会发送请求。

        Args:
            app_id: 有道智云的应用 ID。
            SecretAccessKey: 该应用对应的密钥。
        """
        self.app_id = app_id
        self.SecretAccessKey = SecretAccessKey

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `有道翻译` 翻译一段文本。

        Args:
            内容: 要发送给有道的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            返回首条译文，请求或响应解析失败时返回 `None`。
        """
        return 有道.有道翻译(
            self.app_id, self.SecretAccessKey, 内容, 源语言=源语言, 目标语言=目标语言
        )


class 火山翻译类:
    """火山翻译适配器。"""

    def __init__(self, AccessKeyID: str, SecretAccessKey: str) -> None:
        """保存火山翻译凭据。创建实例时不会发送请求。

        Args:
            AccessKeyID: 有机器翻译权限的火山引擎访问密钥 ID。
            SecretAccessKey: 与该 ID 对应的访问密钥。
        """
        self.AccessKeyID = AccessKeyID
        self.SecretAccessKey = SecretAccessKey

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `火山翻译` 翻译一段文本。

        Args:
            内容: 要发送给火山的原文。
            源语言: 原文的语言代码。`auto` 会转换为空字符串，交给服务识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            返回首条译文，请求或响应解析失败时返回 `None`。
        """
        return 火山.火山翻译(
            self.AccessKeyID, self.SecretAccessKey, 内容, 源语言=源语言, 目标语言=目标语言
        )


class 腾讯翻译类:
    """腾讯翻译适配器。"""

    def __init__(self, SecretId: str, SecretKey: str) -> None:
        """保存腾讯翻译凭据。创建实例时不会发送请求。

        Args:
            SecretId: 开通机器翻译服务的腾讯云密钥 ID。
            SecretKey: 与密钥 ID 配对的密钥内容。
        """
        self.SecretId = SecretId
        self.SecretKey = SecretKey

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `腾讯翻译` 翻译一段文本。

        Args:
            内容: 要发送给腾讯的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            返回译文，捕获到 `TencentCloudSDKException` 时返回 `None`。
        """
        return 腾讯.腾讯翻译(self.SecretId, self.SecretKey, 内容, 源语言=源语言, 目标语言=目标语言)


class 阿里云翻译类:
    """阿里云翻译适配器。"""

    def __init__(self, AccessKeyID: str, AccessKeySecret: str) -> None:
        """保存阿里云翻译凭据。创建实例时不会发送请求。

        Args:
            AccessKeyID: 有机器翻译权限的阿里云访问密钥 ID。
            AccessKeySecret: 该访问密钥对应的密钥内容。
        """
        self.AccessKeyID = AccessKeyID
        self.AccessKeySecret = AccessKeySecret

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `阿里云翻译` 翻译一段文本。

        Args:
            内容: 要发送给阿里云的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            返回译文，请求或响应解析失败时返回 `None`。
        """
        return 阿里云.阿里云翻译(
            self.AccessKeyID, self.AccessKeySecret, 内容, 源语言=源语言, 目标语言=目标语言
        )


class 阿里云2翻译类:
    """使用阿里云网页接口的翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `阿里云翻译2` 翻译一段文本。

        Args:
            内容: 要发送给阿里云网页翻译的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            成功时返回译文，服务拒绝请求时返回其错误消息。
        """
        return 阿里云免费.阿里云翻译2(内容, 源语言=源语言, 目标语言=目标语言)


class 搜狗翻译类:
    """搜狗翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `搜狗翻译` 翻译一段文本。

        Args:
            内容: 要发送给搜狗的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            返回网页中的首条译文，找不到或无法解析时返回空字符串。
        """
        return 搜狗免费.搜狗翻译(内容, 源语言=源语言, 目标语言=目标语言)


class DeepL翻译类:
    """DeepL 翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `DeepL翻译` 翻译一段文本。

        Args:
            内容: 要发送给 DeepL 的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码。提交前会将两种语言代码转成大写。

        Returns:
            返回译文，未取得有效的译文字符串时返回空字符串。
        """
        return DeepL.DeepL翻译(内容, 源语言=源语言, 目标语言=目标语言)


class 爱词霸翻译类:
    """爱词霸翻译适配器。"""

    def 翻译(self, 内容: str, 源语言: str, 目标语言: str) -> str | None:
        """调用 `爱词霸翻译` 翻译一段文本。

        Args:
            内容: 要发送给爱词霸的原文。
            源语言: 原文的语言代码，传入 `auto` 可请求自动识别。
            目标语言: 目标语言代码，须由当前服务支持。

        Returns:
            返回译文，响应中缺少译文字段时返回空字符串。
        """
        return 爱词霸免费.爱词霸翻译(内容, 源语言=源语言, 目标语言=目标语言)
