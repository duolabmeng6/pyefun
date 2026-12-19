<!-- 由 scripts/manual.py 生成，请在源码中维护接口文档。 -->

# 阿里云服务

[返回函数总索引](函数总索引.md) · [按名称速查](函数总索引.md#阿里云服务)

部分扩展依赖特定平台、外部工具或服务授权。使用前请查看[安装方法和验证范围](../使用教程/扩展.md)。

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

函数计算客户端。保留 fc2.Client 的原生接口，中文方法返回 SDK 响应对象。

### 类 阿里云函数计算

使用调用方提供的配置访问函数计算，不主动读取环境变量或配置文件。

#### 阿里云函数计算.__init__

初始化客户端，Timeout 为请求超时秒数。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `endpoint` | `str` | 必填 |
| `accessKeyID` | `str` | 必填 |
| `accessKeySecret` | `str` | 必填 |
| `Timeout` | `float` | 默认 `60` |

#### 阿里云函数计算.调用事件函数

向函数提交事件。异步请求头仅对本次调用生效。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `服务名称` | `str` | 必填 | 函数所属服务。 |
| `函数名称` | `str` | 必填 | 目标函数。 |
| `参数` | `bytes` 或 `str` 或 `None` | 默认 `None` | 原样传给 SDK 的事件数据。 |
| `headers` | `_请求头` | 默认 `None` | 自定义请求头，调用前复制。 |
| `qualifier` | `str` 或 `None` | 默认 `None` | 服务版本或别名。 |
| `异步调用` | `bool` | 默认 `False` | 为 True 时要求服务端异步处理本次事件。 |

**返回值**　`Any`　SDK 响应对象，可通过 data 和 headers 读取响应数据与请求信息。

#### 阿里云函数计算.列出服务

按前缀、标签和分页参数查询一页服务，返回 SDK 响应。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `limit` | `int` 或 `None` | 默认 `None` |
| `nextToken` | `str` 或 `None` | 默认 `None` |
| `prefix` | `str` 或 `None` | 默认 `None` |
| `startKey` | `str` 或 `None` | 默认 `None` |
| `headers` | `_请求头` | 默认 `None` |
| `tags` | `Mapping[str, str]` 或 `None` | 默认 `None` |

**返回值**　`Any`

#### 阿里云函数计算.列出函数

列出指定服务下的一页函数，可用 qualifier 选择版本或别名。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `serviceName` | `str` | 必填 |
| `limit` | `int` 或 `None` | 默认 `None` |
| `nextToken` | `str` 或 `None` | 默认 `None` |
| `prefix` | `str` 或 `None` | 默认 `None` |
| `startKey` | `str` 或 `None` | 默认 `None` |
| `headers` | `_请求头` | 默认 `None` |
| `qualifier` | `str` 或 `None` | 默认 `None` |

**返回值**　`Any`

#### 阿里云函数计算.调用http函数

按指定 HTTP 方法、路径、查询参数和正文调用函数，返回 SDK 响应。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `方法名称` | `str` | 必填 |
| `服务名称` | `str` | 必填 |
| `函数名称` | `str` | 必填 |
| `path` | `str` | 必填 |
| `headers` | `_请求头` | 默认 `None` |
| `params` | `Mapping[str, Any]` 或 `None` | 默认 `None` |
| `body` | `bytes` 或 `str` 或 `None` | 默认 `None` |

**返回值**　`Any`

## pyefun.阿里云SDK.oss

阿里云对象存储。访问授权或存储桶类时加载可选 SDK。

此入口显式导出 2 个名称。

## pyefun.阿里云SDK.oss.oss

对象存储客户端。保留 oss2 原生接口，调用中文方法时透传服务异常。

### 类 获取授权

使用旧版 oss2.Auth 签名方式，调用方自行提供访问凭据。

#### 获取授权.__init__

创建授权对象，不读取本地配置。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `access_key_id` | `str` | 必填 |
| `access_key_secret` | `str` | 必填 |

### 类 初始化Bucket

对单个 OSS 存储桶执行操作。上传和下载方法均返回 SDK 响应。

#### 初始化Bucket.__init__

用授权对象、服务端点和存储桶名称初始化客户端，连接超时以秒为单位。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `auth` | `Any` | 必填 |
| `endpoint` | `str` | 必填 |
| `bucket_name` | `str` | 必填 |
| `is_cname` | `bool` | 默认 `False` |
| `session` | `Any` | 默认 `None` |
| `connect_timeout` | `float` 或 `None` | 默认 `None` |
| `app_name` | `str` | 默认 `""` |
| `enable_crc` | `bool` | 默认 `True` |

#### 初始化Bucket.上传文件

将数据上传到指定对象键，同名对象可能被覆盖。回调参数为已传字节和总字节。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `key` | `str` | 必填 |
| `data` | `Any` | 必填 |
| `headers` | `_请求头` | 默认 `None` |
| `progress_callback` | `_进度回调` | 默认 `None` |

**返回值**　`Any`

#### 初始化Bucket.获取文件

返回可读取的对象响应，byte_range 的起止字节位置均包含在内。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `key` | `str` | 必填 |
| `byte_range` | `_字节范围` | 默认 `None` |
| `headers` | `_请求头` | 默认 `None` |
| `progress_callback` | `_进度回调` | 默认 `None` |
| `process` | `str` 或 `None` | 默认 `None` |
| `params` | `_查询参数` | 默认 `None` |

**返回值**　`Any`

#### 初始化Bucket.删除文件

按对象键和查询参数调用删除操作，保留版本参数及请求头。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `key` | `str` | 必填 |
| `params` | `_查询参数` | 默认 `None` |
| `headers` | `_请求头` | 默认 `None` |

**返回值**　`Any`

#### 初始化Bucket.上传文件从文件路径

上传指定本地文件到对象键，同名对象可能被覆盖。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `key` | `str` | 必填 |
| `filename` | `str` | 必填 |
| `headers` | `_请求头` | 默认 `None` |
| `progress_callback` | `_进度回调` | 默认 `None` |

**返回值**　`Any`

#### 初始化Bucket.下载文件

将对象下载到本地文件，已有文件可能被覆盖。可按闭区间选取字节范围。

| 参数 | 类型 | 传入要求 |
| --- | --- | --- |
| `key` | `str` | 必填 |
| `filename` | `str` | 必填 |
| `byte_range` | `_字节范围` | 默认 `None` |
| `headers` | `_请求头` | 默认 `None` |
| `progress_callback` | `_进度回调` | 默认 `None` |
| `process` | `str` 或 `None` | 默认 `None` |
| `params` | `_查询参数` | 默认 `None` |

**返回值**　`Any`

#### 初始化Bucket.列举文件

按 SDK 迭代顺序返回对象键，最多返回 max_keys 个。

| 参数 | 类型 | 传入要求 | 说明 |
| --- | --- | --- | --- |
| `前缀` | `str` | 默认 `""` | 只列举以该字符串开头的对象。 |
| `delimiter` | `str` | 默认 `""` | 按分隔符归组，默认不归组。 |
| `marker` | `str` | 默认 `""` | 从这个键之后开始列举。 |
| `max_keys` | `int` | 默认 `100` | 总返回数量上限，为零时不发起请求。 |
| `max_retries` | `int` 或 `None` | 默认 `None` | SDK 请求失败时的重试次数。 |
| `headers` | `_请求头` | 默认 `None` | 附加请求头。 |

**返回值**　`list[str]`　对象键或分组前缀列表，最多取指定数量，单页最多请求 1000 项。

| 异常 | 触发条件 |
| --- | --- |
| `ValueError` | max_keys 为负数。 |
