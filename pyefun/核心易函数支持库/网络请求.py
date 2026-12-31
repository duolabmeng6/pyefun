"""提供带中文属性的 HTTP 响应及可复用的 requests 会话。

用 with eRequests() as 客户端 管理连接。在访问完成时读取 客户端.get(url).状态码。
"""

from __future__ import annotations

import re as _re
import sys as _sys
import time
import warnings
from collections.abc import Mapping
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse
from urllib.parse import urlsplit as _urlsplit

if TYPE_CHECKING:
    from requests import Response
else:
    Response = Any

_本模块 = _sys.modules.get(__name__)
if TYPE_CHECKING or __spec__ is None or _本模块 is None or vars(_本模块) is not globals():
    # runpy 返回独立的字典，不能依靠模块属性提供旧名称。
    from http import cookiejar as _网络类型
    from http.cookiejar import CookieJar, LWPCookieJar
else:
    # 函数体内直接读全局变量不会触发 __getattr__。通过模块取属性后，
    # 读类型提示和实际使用 Cookie 时都能按需取得标准库的类。
    _网络类型 = _本模块


def __getattr__(name: str) -> Any:
    if name in ("CookieJar", "LWPCookieJar"):
        from http import cookiejar

        return getattr(cookiejar, name)
    raise AttributeError(f"模块 {__name__!r} 没有属性 {name!r}")


def __dir__() -> list[str]:
    return sorted(globals().keys() | {"CookieJar", "LWPCookieJar"})


_头信息 = str | Mapping[str, str]
_请求数据 = str | bytes | Mapping[str, Any]


class ehttp响应类:
    """包装 HTTP 响应，原始 requests.Response 仍可通过 Response 属性读取。"""

    def __init__(self, obj: Response) -> None:
        """保留原始响应对象，按需读取属性。

        Args:
            obj: 要包装的 `requests.Response` 实例。保留其引用，属性直接从中读取。
        """
        self.Response = obj

    def json(self) -> Any:
        """将响应解析为 JSON。空响应和无效 JSON 引发 ValueError。"""
        return self.Response.json()

    @property
    def 内容(self) -> bytes:
        """返回未经文本解码的响应正文。"""
        return self.Response.content or b""

    @property
    def 文本(self) -> str:
        """按响应编码解码正文，编码未知时使用 requests 的推测结果。"""
        return self.Response.text

    @property
    def 字节集(self) -> bytes:
        """与内容属性相同，返回正文的字节串。"""
        return self.内容

    @property
    def 头信息(self) -> Mapping[str, str]:
        """返回按键名查找时忽略大小写的响应头。"""
        return self.Response.headers

    @property
    def 状态码(self) -> int:
        """返回 HTTP 状态码。连接、证书验证、超时等请求错误返回 0。"""
        return self.Response.status_code

    @property
    def 编码(self) -> str | None:
        """返回响应采用的字符编码，未知时为 None。"""
        return self.Response.encoding

    @property
    def url(self) -> str:
        """返回最终访问地址，包括重定向后的地址。"""
        return self.Response.url

    @property
    def cookies(self) -> _网络类型.CookieJar:
        """返回本次响应设置的 Cookie 集合。"""
        return self.Response.cookies

    @property
    def Location(self) -> str:
        """返回 Location 响应头，缺少此头时引发 KeyError。"""
        return self.头信息["Location"]

    @property
    def 重定向URL(self) -> str:
        """与 Location 相同，地址可能是相对路径。"""
        return self.Location

    @property
    def 访问失败(self) -> bool:
        """沿用旧规则，只有 200、301 和 302 返回 False。其他状态请检查状态码。"""
        return self.状态码 not in (200, 301, 302)


# 只直接读取不会被标准库清理、规范化或检查方括号的常见网络位置。
_常见网址 = _re.compile(
    r"(?:[A-Za-z][A-Za-z0-9+.-]*+:)?//([A-Za-z0-9._~%:@\u4e00-\u9fff-]++)(?:[/?#]|\Z)"
)


def 网址_取域名(url: str) -> str:
    """返回 URL 的网络位置，包含显式端口和用户信息。相对地址返回空文本。

    Args:
        url: 带协议或以 `//` 开头的网址。省略协议和双斜杠时会按相对地址解析。

    Examples:
        from pyefun.网络 import 网址_取域名

        assert 网址_取域名("https://example.org:8443/订单") == "example.org:8443"
        assert 网址_取域名("/订单") == ""
    """
    if type(url) is not str:
        return urlparse(url).netloc
    # 标准库先移除换行和制表符，分开的两个斜杠可能因此相连。
    if "//" not in url and "\n" not in url and "\r" not in url and "\t" not in url:
        return ""
    if 匹配 := _常见网址.match(url):
        return 匹配[1]
    return _urlsplit(url).netloc


def 屏蔽Requests中的警告信息() -> None:
    """过滤 requests 模块的资源警告，保留 TLS 证书和连接安全提示。"""
    warnings.filterwarnings("ignore", category=ResourceWarning, module=r"requests(?:\.|$)")


def _解析头信息(数据: _头信息) -> dict[str, str]:
    """按第一个冒号分隔每行，保留请求头值中的冒号。"""
    if isinstance(数据, Mapping):
        return {名称: str(值) for 名称, 值 in 数据.items()}
    结果 = {}
    for 行 in 数据.splitlines():
        名称, 分隔, 值 = 行.partition(":")
        if 分隔 and 名称.strip():
            结果[名称.strip()] = 值.strip()
    return 结果


class eRequests:
    """复用连接并管理 Cookie。推荐使用 with，退出时保存持久 Cookie 并关闭连接。

    Args:
        cookies文件路径: LWP 文本文件路径。默认只在内存中管理 Cookie。
        访问失败重试次数: 建立连接失败后的最大重试次数，默认 0。
        全局头信息: 传入字典或每行一个“名称: 值”的文本。
    """

    默认头信息 = "Accept: */*"
    调试信息_不显示Cookie = True
    cookies文件路径: str | Path = ""
    全局头信息: _头信息 = ""

    def __init__(
        self, cookies文件路径: str | Path = "", 访问失败重试次数: int = 0, 全局头信息: _头信息 = ""
    ) -> None:
        """创建独立会话。已有 Cookie 文件格式不正确时引发 LoadError。"""
        import requests
        from requests.adapters import DEFAULT_RETRIES, HTTPAdapter

        self.req = requests.Session()
        self._已关闭 = False
        self.调试信息 = True  # 保留历史布尔含义，True 表示关闭打印。
        # Session 已经为 HTTP 和 HTTPS 各建了一个独立的默认适配器。
        if 访问失败重试次数 != DEFAULT_RETRIES:
            for 协议 in ("http://", "https://"):
                self.req.mount(协议, HTTPAdapter(max_retries=访问失败重试次数))
        self.设置自动管理cookies(cookies文件路径)
        self.设置全局头信息(全局头信息)
        self.设置全局HTTP代理("")

    def __enter__(self) -> eRequests:
        """返回当前会话。"""
        return self

    def __exit__(self, *异常: object) -> None:
        """保存 Cookie、释放连接，向调用方传递原始异常。

        Args:
            异常: 由 `with` 传入异常类型、异常对象和回溯。正常退出时这三项均为 None。
        """
        self.关闭()

    def __del__(self) -> None:
        """兼容遗留代码的自动保存。需要检查保存结果时请显式调用关闭。"""
        if hasattr(self, "_已关闭"):
            with suppress(OSError):
                self.关闭()

    def 关闭(self) -> None:
        """保存持久 Cookie 并关闭连接，重复调用无影响。文件写入错误向外传递。"""
        if not self._已关闭:
            self._已关闭 = True
            try:
                self.cookies保存到文件()
            finally:
                self.req.close()

    def 设置自动管理cookies(self, 文件路径: str | Path) -> None:
        """替换会话 Cookie 集合。非空路径存在时读取 LWP 文件，空路径禁用持久化。

        Args:
            文件路径: LWP 格式文件路径。传空字符串会清空现有 Cookie 并关闭文件保存。

        Raises:
            LoadError: 已存在的非空文件不符合 LWP 格式。
            OSError: 无法读取指定文件。
        """
        jar = None
        if 文件路径 and (路径 := Path(文件路径)).exists() and 路径.stat().st_size:
            jar = _网络类型.LWPCookieJar(str(文件路径))
            jar.load()
        # 读取失败时保留原会话。空路径也要清除已有 Cookie。
        self.req.cookies.clear()
        if jar is not None:
            self.req.cookies.update(jar)
        self.cookies文件路径 = 文件路径

    def cookies保存到文件(self) -> None:
        """按需创建父目录并保存未过期的持久 Cookie。文件为明文，请妥善保管。"""
        if self.cookies文件路径:
            Path(self.cookies文件路径).parent.mkdir(parents=True, exist_ok=True)
            jar = _网络类型.LWPCookieJar(str(self.cookies文件路径))
            for cookie in self.req.cookies:
                jar.set_cookie(cookie)
            jar.save()

    def 设置全局HTTP代理(self, 代理ip: str) -> None:
        """设置 HTTP 和 HTTPS 使用的代理地址，空字符串恢复 requests 的环境设置。

        Args:
            代理ip: 含协议、地址与端口的代理 URL。清空后仍可能使用环境变量指定的代理。
        """
        self.全局HTTP代理 = {"http": 代理ip, "https": 代理ip} if 代理ip else {}

    def 设置全局头信息(self, 全局头信息: _头信息) -> None:
        """设置会话请求头，字典和多行文本均可。单次请求头优先。

        Args:
            全局头信息: 会话内复用的头字段字典或每行一个 `名称: 值` 的文本。再次设置会替换上一次的全局头。
        """
        self.全局头信息 = dict(全局头信息) if isinstance(全局头信息, Mapping) else 全局头信息

    def 关闭调试信息(self, 关闭调试信息: bool = True) -> None:
        """控制当前会话的调试输出。日志省略 URL 和 Cookie。

        Args:
            关闭调试信息: True 关闭输出，False 为后续请求打印方法、状态码和耗时。
        """
        self.调试信息 = 关闭调试信息

    def get(
        self,
        url: str,
        附加头信息: _头信息 = "",
        允许重定向: bool = True,
        超时: float = 15,
        不使用代理访问: bool = False,
    ) -> ehttp响应类:
        """请求资源。超时单位为秒，默认允许重定向。

        Args:
            url: 目标的完整 HTTP 或 HTTPS 地址。
            附加头信息: 请求头字典或每行一个 `名称: 值` 的文本。同名字段会覆盖会话设置。
            允许重定向: 设为 False 可自行检查跳转状态码和 Location 响应头。
            超时: 连接和读取各自的超时秒数，不限制请求总耗时。
            不使用代理访问: 设为 True 会跳过会话和环境中设置的代理。

        Returns:
            可读取状态码和响应头。连接失败、超时等请求异常会得到状态码 0。

        Raises:
            RuntimeError: 会话已关闭。
        """
        return self.访问(url, "GET", "", 附加头信息, 允许重定向, 超时, 不使用代理访问)

    def delete(
        self,
        url: str,
        附加头信息: _头信息 = "",
        允许重定向: bool = True,
        超时: float = 15,
        不使用代理访问: bool = False,
    ) -> ehttp响应类:
        """发送 DELETE 请求，可能删除服务端资源。

        Args:
            url: 目标的完整 HTTP 或 HTTPS 地址。
            附加头信息: 请求头字典或每行一个 `名称: 值` 的文本。同名字段会覆盖会话设置。
            允许重定向: 设为 False 可自行检查跳转状态码和 Location 响应头。
            超时: 连接和读取各自的超时秒数，不限制请求总耗时。
            不使用代理访问: 设为 True 会跳过会话和环境中设置的代理。

        Returns:
            可读取状态码和响应头。连接失败、超时等请求异常会得到状态码 0。

        Raises:
            RuntimeError: 会话已关闭。
        """
        return self.访问(url, "DELETE", "", 附加头信息, 允许重定向, 超时, 不使用代理访问)

    def head(
        self,
        url: str,
        附加头信息: _头信息 = "",
        允许重定向: bool = True,
        超时: float = 15,
        不使用代理访问: bool = False,
    ) -> ehttp响应类:
        """发送 HEAD 请求获取响应头，不读取正文。

        Args:
            url: 目标的完整 HTTP 或 HTTPS 地址。
            附加头信息: 请求头字典或每行一个 `名称: 值` 的文本。同名字段会覆盖会话设置。
            允许重定向: 设为 False 可自行检查跳转状态码和 Location 响应头。
            超时: 连接和读取各自的超时秒数，不限制请求总耗时。
            不使用代理访问: 设为 True 会跳过会话和环境中设置的代理。

        Returns:
            可读取状态码和响应头。连接失败、超时等请求异常会得到状态码 0。

        Raises:
            RuntimeError: 会话已关闭。
        """
        return self.访问(url, "HEAD", "", 附加头信息, 允许重定向, 超时, 不使用代理访问)

    def options(
        self,
        url: str,
        附加头信息: _头信息 = "",
        允许重定向: bool = True,
        超时: float = 15,
        不使用代理访问: bool = False,
    ) -> ehttp响应类:
        """发送 OPTIONS 请求查询资源支持的操作。

        Args:
            url: 目标的完整 HTTP 或 HTTPS 地址。
            附加头信息: 请求头字典或每行一个 `名称: 值` 的文本。同名字段会覆盖会话设置。
            允许重定向: 设为 False 可自行检查跳转状态码和 Location 响应头。
            超时: 连接和读取各自的超时秒数，不限制请求总耗时。
            不使用代理访问: 设为 True 会跳过会话和环境中设置的代理。

        Returns:
            可读取状态码和响应头。连接失败、超时等请求异常会得到状态码 0。

        Raises:
            RuntimeError: 会话已关闭。
        """
        return self.访问(url, "OPTIONS", "", 附加头信息, 允许重定向, 超时, 不使用代理访问)

    def post(
        self,
        url: str,
        发送文本: _请求数据 = "",
        附加头信息: _头信息 = "",
        允许重定向: bool = True,
        超时: float = 15,
        不使用代理访问: bool = False,
        上传文件: Mapping[str, Any] | None = None,
    ) -> ehttp响应类:
        """发送 POST 请求。可传表单字典或文本，上传文件时由 requests 生成分隔符。

        Args:
            url: 目标的完整 HTTP 或 HTTPS 地址。
            发送文本: 表单字段字典、字符串或字节串。与文件一起上传时使用表单字典。
            附加头信息: 请求头字典或每行一个 `名称: 值` 的文本。同名字段会覆盖会话设置。
            允许重定向: 设为 False 可自行检查跳转状态码和 Location 响应头。
            超时: 连接和读取各自的超时秒数，不限制请求总耗时。
            不使用代理访问: 设为 True 会跳过会话和环境中设置的代理。
            上传文件: 按表单字段名映射到文件对象或 requests 接受的文件元组，调用方负责关闭文件。

        Returns:
            可读取状态码和响应头。连接失败、超时等请求异常会得到状态码 0。

        Raises:
            RuntimeError: 会话已关闭。
        """
        return self.访问(
            url, "POST", 发送文本, 附加头信息, 允许重定向, 超时, 不使用代理访问, 上传文件
        )

    def 访问(
        self,
        url: str,
        访问方法: str = "GET",
        发送文本: _请求数据 = "",
        附加头信息: _头信息 = "",
        允许重定向: bool = True,
        超时: float = 15,
        不使用代理访问: bool = False,
        上传文件: Mapping[str, Any] | None = None,
    ) -> ehttp响应类:
        """按指定 HTTP 方法访问地址，使用 requests 默认的 TLS 证书验证。

        Args:
            url: 完整请求地址。
            访问方法: 请求方法，大小写均可。
            发送文本: 字节、文本或表单字段。
            附加头信息: 字典或多行文本，仅对本次请求有效。
            允许重定向: 是否自动跟随跳转。
            超时: 连接及读取各自的超时秒数。
            不使用代理访问: 忽略会话和环境的 HTTP 及 HTTPS 代理。
            上传文件: 按 requests 的 files 参数约定填写，文件句柄由调用方关闭。

        Returns:
            响应对象。请求异常时状态码为 0，参数错误可能直接引发 ValueError。

        Raises:
            RuntimeError: 会话已关闭。
        """
        import requests
        from requests.structures import CaseInsensitiveDict

        if self._已关闭:
            raise RuntimeError("会话已关闭")
        headers = CaseInsensitiveDict(_解析头信息(self.默认头信息))
        headers.update(_解析头信息(self.全局头信息))
        headers.update(_解析头信息(附加头信息))
        方法 = 访问方法.upper()
        if 方法 == "POST" and not 上传文件:
            headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        代理 = {"http": "", "https": "", "all": ""} if 不使用代理访问 else self.全局HTTP代理
        开始 = time.monotonic()
        try:
            响应 = self.req.request(
                方法,
                url,
                data=发送文本,
                headers=headers,
                files=上传文件,
                proxies=代理,
                timeout=超时,
                allow_redirects=允许重定向,
            )
        except requests.RequestException:
            响应 = requests.Response()
            响应.url = url
            响应.status_code = 0
        if not self.调试信息:
            print(f"{方法} 状态码 {响应.status_code} 耗时 {time.monotonic() - 开始:.3f}s")
        return ehttp响应类(响应)


# 旧脚本也会从这个模块直接按星号导入，保留原来的名称和顺序。
__all__ = [
    "annotations",
    "time",
    "warnings",
    "Mapping",
    "suppress",
    "CookieJar",
    "LWPCookieJar",
    "Path",
    "TYPE_CHECKING",
    "Any",
    "urlparse",
    "Response",
    "ehttp响应类",
    "网址_取域名",
    "屏蔽Requests中的警告信息",
    "eRequests",
]
