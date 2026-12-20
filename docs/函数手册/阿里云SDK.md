<!-- 由 scripts/manual.py 生成，请在源码中维护接口文档。 -->

# 阿里云服务

[返回函数总索引](函数总索引.md) · [按名称速查](函数总索引.md#阿里云服务)

安装 `pyefun[cloud]` 后再导入客户端。访问云资源需要相应的授权，操作可能产生费用。[安装方法和验证范围](../使用教程/扩展.md)

| 模块 | 主要用途 |
| --- | --- |
| [包入口](#pyefun阿里云sdk) | 对象存储 OSS、函数计算 FC |
| [fc](#pyefun阿里云sdkfc) | 阿里云函数计算 |
| [fc.fc](#pyefun阿里云sdkfcfc) | 函数计算客户端 |
| [oss](#pyefun阿里云sdkoss) | 阿里云对象存储 |
| [oss.oss](#pyefun阿里云sdkossoss) | 对象存储客户端 |

## pyefun.阿里云SDK

阿里云适配器。安装 pyefun[cloud] 后，按需从 fc 或 oss 子包导入中文接口。

此模块没有直接声明公开函数或类，动态导入与第三方接口不在此展开。

## pyefun.阿里云SDK.fc

阿里云函数计算。访问客户端类时加载可选 SDK。

此入口显式导出 1 个名称。

## pyefun.阿里云SDK.fc.fc

函数计算客户端。保留 fc2.Client 的原生接口。事件调用和 HTTP 调用的响应类型不同。

### 类 阿里云函数计算

使用调用方提供的配置访问函数计算，不主动读取环境变量或配置文件。

#### 阿里云函数计算.__init__

初始化客户端，Timeout 为请求超时秒数。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `endpoint` | `str` | 必填 | 目标账号及地域的函数计算服务端点。 |
| `accessKeyID` | `str` | 必填 | 阿里云访问密钥的 ID，需具备相应资源的操作权限。 |
| `accessKeySecret` | `str` | 必填 | 与该 ID 配对的访问密钥，请从安全配置读取。 |
| `Timeout` | `float` | 默认 `60` | 请求超时秒数，传给 fc2 客户端。 |

#### 阿里云函数计算.调用事件函数

向函数提交事件。异步请求头仅对本次调用生效。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `服务名称` | `str` | 必填 | 函数所属服务。 |
| `函数名称` | `str` | 必填 | 目标函数。 |
| `参数` | `bytes` 或 `str` 或 `None` | 默认 `None` | 原样传给 SDK 的事件数据。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 自定义请求头，调用前复制。 |
| `qualifier` | `str` 或 `None` | 默认 `None` | 服务版本或别名。 |
| `异步调用` | `bool` | 默认 `False` | 为 True 时要求服务端异步处理本次事件。 |

**返回值**　`Any`　SDK 响应对象，可通过 data 和 headers 读取响应数据与请求信息。

#### 阿里云函数计算.列出服务

按前缀、标签和分页参数查询一页服务，返回 SDK 响应。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `limit` | `int` 或 `None` | 默认 `None` | 本页最多请求的记录数。 |
| `nextToken` | `str` 或 `None` | 默认 `None` | 上一页响应中的分页令牌，首次查询时省略。 |
| `prefix` | `str` 或 `None` | 默认 `None` | 只匹配名称以该文本开头的记录。 |
| `startKey` | `str` 或 `None` | 默认 `None` | 开始列举的位置，按名称定位。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。 |
| `tags` | `Mapping[str, str]` 或 `None` | 默认 `None` | 筛选服务的标签键值对。 |

**返回值**　`Any`

#### 阿里云函数计算.列出函数

列出指定服务下的一页函数，可用 qualifier 选择版本或别名。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `serviceName` | `str` | 必填 | 目标函数所在的服务名。 |
| `limit` | `int` 或 `None` | 默认 `None` | 本页最多请求的记录数。 |
| `nextToken` | `str` 或 `None` | 默认 `None` | 上一页响应中的分页令牌，首次查询时省略。 |
| `prefix` | `str` 或 `None` | 默认 `None` | 只匹配名称以该文本开头的记录。 |
| `startKey` | `str` 或 `None` | 默认 `None` | 开始列举的位置，按名称定位。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。 |
| `qualifier` | `str` 或 `None` | 默认 `None` | 要查询的服务版本号或别名。 |

**返回值**　`Any`

#### 阿里云函数计算.调用http函数

通过函数的 HTTP 触发器发送请求。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `方法名称` | `str` | 必填 | HTTP 请求方法，例如 `GET` 或 `POST`。 |
| `服务名称` | `str` | 必填 | 目标函数所属的服务名。 |
| `函数名称` | `str` | 必填 | 已配置 HTTP 触发器的函数名。 |
| `path` | `str` | 必填 | 追加到函数名后的路径。非空路径应以 `/` 开头，例如 `/orders`。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。 |
| `params` | `Mapping[str, Any]` 或 `None` | 默认 `None` | URL 查询参数，请传入字典或 `None`。 |
| `body` | `bytes` 或 `str` 或 `None` | 默认 `None` | 原样交给 SDK 的请求正文。 |

**返回值**　`Any`　fc2 2.5.2 返回 `requests.Response`，可用 `status_code` 和 `content` 读取状态码与响应体。

| 异常 | 触发条件 |
| --- | --- |
| `TypeError` | fc2 2.5.2 收到的 `params` 既不是字典也不是 `None`。 |

## pyefun.阿里云SDK.oss

阿里云对象存储。访问授权或存储桶类时加载可选 SDK。

此入口显式导出 2 个名称。

## pyefun.阿里云SDK.oss.oss

对象存储客户端。保留 oss2 原生接口，调用中文方法时透传服务异常。

### 类 获取授权

使用旧版 oss2.Auth 签名方式，调用方自行提供访问凭据。

#### 获取授权.__init__

创建授权对象，不读取本地配置。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `access_key_id` | `str` | 必填 | 阿里云访问密钥的 ID，需具备相应资源的操作权限。 |
| `access_key_secret` | `str` | 必填 | 与该 ID 配对的访问密钥，请从安全配置读取。 |

### 类 初始化Bucket

对单个 OSS 存储桶执行操作。上传和下载方法均返回 SDK 响应。

#### 初始化Bucket.__init__

用授权对象、服务端点和存储桶名称初始化客户端，连接超时以秒为单位。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `auth` | `Any` | 必填 | 授权对象，可由 `获取授权` 创建。 |
| `endpoint` | `str` | 必填 | 目标地域的 OSS 访问端点或绑定的自定义域名。 |
| `bucket_name` | `str` | 必填 | 已创建的存储桶名称。 |
| `is_cname` | `bool` | 默认 `False` | 使用已绑定到该桶的自定义域名时设为 `True`。 |
| `session` | `Any` | 默认 `None` | 可复用的 oss2 请求会话，省略时由 SDK 创建。 |
| `connect_timeout` | `float` 或 `None` | 默认 `None` | 建立连接的超时秒数，省略时沿用 SDK 默认值。 |
| `app_name` | `str` | 默认 `""` | 加入请求 User-Agent 的应用标识。 |
| `enable_crc` | `bool` | 默认 `True` | 是否让 SDK 执行 CRC 数据完整性校验。 |

#### 初始化Bucket.上传文件

将数据上传到指定对象键，同名对象可能被覆盖。回调参数为已传字节和总字节。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `key` | `str` | 必填 | 桶内的对象键，包含完整前缀，例如 `images/logo.png`。 |
| `data` | `Any` | 必填 | 直接上传的内容，可传字节串或可读的二进制流。传文件路径请用 `上传文件从文件路径`。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。 |
| `progress_callback` | <code>Callable[[int, int &#124; None], None]</code> 或 `None` | 默认 `None` | 回调接收已传字节数和总字节数。总大小未知时第二个参数可能为 `None`。 |

**返回值**　`Any`

#### 初始化Bucket.获取文件

返回可读取的对象响应，byte_range 的起止字节位置均包含在内。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `key` | `str` | 必填 | 桶内的对象键，包含完整前缀，例如 `images/logo.png`。 |
| `byte_range` | <code>tuple[int &#124; None, int &#124; None]</code> 或 `None` | 默认 `None` | 从 0 开始的字节区间，两端均包含。`(0, 99)` 表示前 100 字节，省略时读取整个对象。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。 |
| `progress_callback` | <code>Callable[[int, int &#124; None], None]</code> 或 `None` | 默认 `None` | 回调接收已传字节数和总字节数。总大小未知时第二个参数可能为 `None`。 |
| `process` | `str` 或 `None` | 默认 `None` | 交给 OSS 的处理指令，例如图片缩放参数。指定指令时，SDK 会修改传入的 `params` 字典。 |
| `params` | `Mapping[str, Any]` 或 `None` | 默认 `None` | 附加查询参数，例如通过 `versionId` 指定对象版本。建议传入独立的字典。 |

**返回值**　`Any`

| 异常 | 触发条件 |
| --- | --- |
| `oss2.exceptions.NoSuchKey` | 存储桶中没有指定的对象。 |

#### 初始化Bucket.删除文件

按对象键和查询参数调用删除操作，保留版本参数及请求头。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `key` | `str` | 必填 | 桶内的对象键，包含完整前缀，例如 `images/logo.png`。 |
| `params` | `Mapping[str, Any]` 或 `None` | 默认 `None` | 附加查询参数，例如通过 `versionId` 指定对象版本。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。 |

**返回值**　`Any`

#### 初始化Bucket.上传文件从文件路径

上传指定本地文件到对象键，同名对象可能被覆盖。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `key` | `str` | 必填 | 桶内的对象键，包含完整前缀，例如 `images/logo.png`。 |
| `filename` | `str` | 必填 | 已有本地文件的路径，SDK 会读取其中的内容。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。 |
| `progress_callback` | <code>Callable[[int, int &#124; None], None]</code> 或 `None` | 默认 `None` | 回调接收已传字节数和总字节数。总大小未知时第二个参数可能为 `None`。 |

**返回值**　`Any`

#### 初始化Bucket.下载文件

将对象下载到本地文件。下载成功后才替换同名文件，SDK 异常会传给调用方。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `key` | `str` | 必填 | 桶内的对象键，包含完整前缀，例如 `images/logo.png`。 |
| `filename` | `str` | 必填 | 本地保存路径，写入前请确认目录存在且允许覆盖。 |
| `byte_range` | <code>tuple[int &#124; None, int &#124; None]</code> 或 `None` | 默认 `None` | 从 0 开始的字节区间，两端均包含。`(0, 99)` 表示前 100 字节，省略时读取整个对象。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 随本次请求发送的 HTTP 请求头，以名称和值组成的映射传入。 |
| `progress_callback` | <code>Callable[[int, int &#124; None], None]</code> 或 `None` | 默认 `None` | 回调接收已传字节数和总字节数。总大小未知时第二个参数可能为 `None`。 |
| `process` | `str` 或 `None` | 默认 `None` | 交给 OSS 的处理指令，例如图片缩放参数。指定指令时，SDK 会修改传入的 `params` 字典。 |
| `params` | `Mapping[str, Any]` 或 `None` | 默认 `None` | 附加查询参数，例如通过 `versionId` 指定对象版本。建议传入独立的字典。 |

**返回值**　`Any`

| 异常 | 触发条件 |
| --- | --- |
| `oss2.exceptions.NoSuchKey` | 存储桶中没有指定的对象。 |

#### 初始化Bucket.列举文件

按 SDK 迭代顺序返回对象键，最多返回 max_keys 个。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `前缀` | `str` | 默认 `""` | 只列举以该字符串开头的对象。 |
| `delimiter` | `str` | 默认 `""` | 按分隔符归组，默认不归组。 |
| `marker` | `str` | 默认 `""` | 从这个键之后开始列举。 |
| `max_keys` | `int` | 默认 `100` | 总返回数量上限，为零时不发起请求。 |
| `max_retries` | `int` 或 `None` | 默认 `None` | SDK 请求失败时的重试次数。 |
| `headers` | `Mapping[str, str]` 或 `None` | 默认 `None` | 附加请求头。 |

**返回值**　`list[str]`　对象键或分组前缀列表，最多取指定数量，单页最多请求 1000 项。

| 异常 | 触发条件 |
| --- | --- |
| `ValueError` | max_keys 为负数。 |
