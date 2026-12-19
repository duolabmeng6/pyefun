<!-- 由 scripts/manual.py 生成，请在源码中维护接口文档。 -->

# 阿里云服务

[返回函数总索引](函数总索引.md)

签名中的 `=...` 表示参数可以省略。方法保留 `self` 和 `cls`，通过实例或类调用时无需手动传入。

本卷记录扩展源码。部分接口需要选装库、特定平台、外部工具或服务授权，收录不代表已完成真实环境验证。

## pyefun.阿里云SDK

阿里云适配器。安装 pyefun[cloud] 后，按需从 fc 或 oss 子包导入中文接口。

此模块没有直接声明公开函数或类，动态导入与第三方接口不在此展开。

## pyefun.阿里云SDK.fc

阿里云函数计算。访问客户端类时加载可选 SDK。

此入口显式导出 1 个名称。

## pyefun.阿里云SDK.fc.fc

函数计算客户端。保留 fc2.Client 的原生接口，中文方法返回 SDK 响应对象。

### 类 阿里云函数计算

使用调用方提供的配置访问函数计算，不主动读取环境变量或配置文件。

#### 阿里云函数计算.__init__

`__init__(self, endpoint: str, accessKeyID: str, accessKeySecret: str, Timeout: float=...) -> None`

初始化客户端，Timeout 为请求超时秒数。

#### 阿里云函数计算.调用事件函数

`调用事件函数(self, 服务名称: str, 函数名称: str, 参数: bytes | str | None=..., headers: _请求头=..., qualifier: str | None=..., 异步调用: bool=...) -> Any`

向函数提交事件。异步请求头仅对本次调用生效。

````text
Args:
    服务名称: 函数所属服务。
    函数名称: 目标函数。
    参数: 原样传给 SDK 的事件数据。
    headers: 自定义请求头，调用前复制。
    qualifier: 服务版本或别名。
    异步调用: 为 True 时要求服务端异步处理本次事件。

Returns:
    SDK 响应对象，可通过 data 和 headers 读取响应数据与请求信息。
````

#### 阿里云函数计算.列出服务

`列出服务(self, limit: int | None=..., nextToken: str | None=..., prefix: str | None=..., startKey: str | None=..., headers: _请求头=..., tags: Mapping[str, str] | None=...) -> Any`

按前缀、标签和分页参数查询一页服务，返回 SDK 响应。

#### 阿里云函数计算.列出函数

`列出函数(self, serviceName: str, limit: int | None=..., nextToken: str | None=..., prefix: str | None=..., startKey: str | None=..., headers: _请求头=..., qualifier: str | None=...) -> Any`

列出指定服务下的一页函数，可用 qualifier 选择版本或别名。

#### 阿里云函数计算.调用http函数

`调用http函数(self, 方法名称: str, 服务名称: str, 函数名称: str, path: str, headers: _请求头=..., params: Mapping[str, Any] | None=..., body: bytes | str | None=...) -> Any`

按指定 HTTP 方法、路径、查询参数和正文调用函数，返回 SDK 响应。

## pyefun.阿里云SDK.oss

阿里云对象存储。访问授权或存储桶类时加载可选 SDK。

此入口显式导出 2 个名称。

## pyefun.阿里云SDK.oss.oss

对象存储客户端。保留 oss2 原生接口，调用中文方法时透传服务异常。

### 类 获取授权

使用旧版 oss2.Auth 签名方式，调用方自行提供访问凭据。

#### 获取授权.__init__

`__init__(self, access_key_id: str, access_key_secret: str) -> None`

创建授权对象，不读取本地配置。

### 类 初始化Bucket

对单个 OSS 存储桶执行操作。上传和下载方法均返回 SDK 响应。

#### 初始化Bucket.__init__

`__init__(self, auth: Any, endpoint: str, bucket_name: str, is_cname: bool=..., session: Any=..., connect_timeout: float | None=..., app_name: str=..., enable_crc: bool=...) -> None`

用授权对象、服务端点和存储桶名称初始化客户端，连接超时以秒为单位。

#### 初始化Bucket.上传文件

`上传文件(self, key: str, data: Any, headers: _请求头=..., progress_callback: _进度回调=...) -> Any`

将数据上传到指定对象键，同名对象可能被覆盖。回调参数为已传字节和总字节。

#### 初始化Bucket.获取文件

`获取文件(self, key: str, byte_range: _字节范围=..., headers: _请求头=..., progress_callback: _进度回调=..., process: str | None=..., params: _查询参数=...) -> Any`

返回可读取的对象响应，byte_range 的起止字节位置均包含在内。

#### 初始化Bucket.删除文件

`删除文件(self, key: str, params: _查询参数=..., headers: _请求头=...) -> Any`

按对象键和查询参数调用删除操作，保留版本参数及请求头。

#### 初始化Bucket.上传文件从文件路径

`上传文件从文件路径(self, key: str, filename: str, headers: _请求头=..., progress_callback: _进度回调=...) -> Any`

上传指定本地文件到对象键，同名对象可能被覆盖。

#### 初始化Bucket.下载文件

`下载文件(self, key: str, filename: str, byte_range: _字节范围=..., headers: _请求头=..., progress_callback: _进度回调=..., process: str | None=..., params: _查询参数=...) -> Any`

将对象下载到本地文件，已有文件可能被覆盖。可按闭区间选取字节范围。

#### 初始化Bucket.列举文件

`列举文件(self, 前缀: str=..., delimiter: str=..., marker: str=..., max_keys: int=..., max_retries: int | None=..., headers: _请求头=...) -> list[str]`

按 SDK 迭代顺序返回对象键，最多返回 max_keys 个。

````text
Args:
    前缀: 只列举以该字符串开头的对象。
    delimiter: 按分隔符归组，默认不归组。
    marker: 从这个键之后开始列举。
    max_keys: 总返回数量上限，为零时不发起请求。
    max_retries: SDK 请求失败时的重试次数。
    headers: 附加请求头。

Returns:
    对象键或分组前缀列表，最多取指定数量，单页最多请求 1000 项。

Raises:
    ValueError: max_keys 为负数。
````
