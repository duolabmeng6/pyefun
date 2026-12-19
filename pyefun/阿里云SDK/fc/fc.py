"""函数计算客户端。保留 fc2.Client 的原生接口。事件调用和 HTTP 调用的响应类型不同。"""

from collections.abc import Mapping
from typing import Any

from .. import _加载SDK

fc2 = _加载SDK("fc2")

__all__ = ["阿里云函数计算"]

_请求头 = Mapping[str, str] | None


class 阿里云函数计算(fc2.Client):
    """使用调用方提供的配置访问函数计算，不主动读取环境变量或配置文件。"""

    def __init__(
        self, endpoint: str, accessKeyID: str, accessKeySecret: str, Timeout: float = 60
    ) -> None:
        """初始化客户端，Timeout 为请求超时秒数。

        Args:
            endpoint: 目标账号及地域的函数计算服务端点。
            accessKeyID: 阿里云访问密钥的 ID，需具备相应资源的操作权限。
            accessKeySecret: 与该 ID 配对的访问密钥，请从安全配置读取。
            Timeout: 请求超时秒数，传给 fc2 客户端。
        """
        super().__init__(
            endpoint=endpoint,
            accessKeyID=accessKeyID,
            accessKeySecret=accessKeySecret,
            Timeout=Timeout,
        )

    def 调用事件函数(
        self,
        服务名称: str,
        函数名称: str,
        参数: bytes | str | None = None,
        headers: _请求头 = None,
        qualifier: str | None = None,
        异步调用: bool = False,
    ) -> Any:
        """向函数提交事件。异步请求头仅对本次调用生效。

        Args:
            服务名称: 函数所属服务。
            函数名称: 目标函数。
            参数: 原样传给 SDK 的事件数据。
            headers: 自定义请求头，调用前复制。
            qualifier: 服务版本或别名。
            异步调用: 为 True 时要求服务端异步处理本次事件。

        Returns:
            SDK 响应对象，可通过 data 和 headers 读取响应数据与请求信息。
        """
        请求头 = dict(headers or {})
        if 异步调用:
            请求头 = {键: 值 for 键, 值 in 请求头.items() if 键.lower() != "x-fc-invocation-type"}
            请求头["x-fc-invocation-type"] = "Async"
        return self.invoke_function(服务名称, 函数名称, 参数, headers=请求头, qualifier=qualifier)

    def 列出服务(
        self,
        limit: int | None = None,
        nextToken: str | None = None,
        prefix: str | None = None,
        startKey: str | None = None,
        headers: _请求头 = None,
        tags: Mapping[str, str] | None = None,
    ) -> Any:
        """按前缀、标签和分页参数查询一页服务，返回 SDK 响应。

        Args:
            limit: 本页最多请求的记录数。
            nextToken: 上一页响应中的分页令牌，首次查询时省略。
            prefix: 只匹配名称以该文本开头的记录。
            startKey: 开始列举的位置，按名称定位。
            headers: 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。
            tags: 筛选服务的标签键值对。
        """
        return self.list_services(
            limit=limit,
            nextToken=nextToken,
            prefix=prefix,
            startKey=startKey,
            headers=dict(headers or {}),
            tags=tags,
        )

    def 列出函数(
        self,
        serviceName: str,
        limit: int | None = None,
        nextToken: str | None = None,
        prefix: str | None = None,
        startKey: str | None = None,
        headers: _请求头 = None,
        qualifier: str | None = None,
    ) -> Any:
        """列出指定服务下的一页函数，可用 qualifier 选择版本或别名。

        Args:
            serviceName: 目标函数所在的服务名。
            limit: 本页最多请求的记录数。
            nextToken: 上一页响应中的分页令牌，首次查询时省略。
            prefix: 只匹配名称以该文本开头的记录。
            startKey: 开始列举的位置，按名称定位。
            headers: 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。
            qualifier: 要查询的服务版本号或别名。
        """
        return self.list_functions(
            serviceName=serviceName,
            limit=limit,
            nextToken=nextToken,
            prefix=prefix,
            startKey=startKey,
            headers=dict(headers or {}),
            qualifier=qualifier,
        )

    def 调用http函数(
        self,
        方法名称: str,
        服务名称: str,
        函数名称: str,
        path: str,
        headers: _请求头 = None,
        params: Mapping[str, Any] | None = None,
        body: bytes | str | None = None,
    ) -> Any:
        """通过函数的 HTTP 触发器发送请求。

        Args:
            方法名称: HTTP 请求方法，例如 `GET` 或 `POST`。
            服务名称: 目标函数所属的服务名。
            函数名称: 已配置 HTTP 触发器的函数名。
            path: 追加到函数名后的路径。非空路径应以 `/` 开头，例如 `/orders`。
            headers: 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。
            params: URL 查询参数，请传入字典或 `None`。
            body: 原样交给 SDK 的请求正文。

        Returns:
            fc2 2.5.2 返回 `requests.Response`，可用 `status_code` 和 `content` 读取状态码与响应体。

        Raises:
            TypeError: fc2 2.5.2 收到的 `params` 既不是字典也不是 `None`。
        """
        return self.do_http_request(
            方法名称,
            服务名称,
            函数名称,
            path,
            headers=dict(headers or {}),
            params=params,
            body=body,
        )
