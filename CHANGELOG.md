# 版本记录

## 2.0.0rc1 候选版（未发布）

使用 Python 3.11 及以上版本。保留 1.x 的中文函数、精易别名和星号导入，添加八个按用途划分的入口。整理可选依赖、说明文档与按任务组织的离线测试。

日期计算默认改用 Python 标准库。保留可选的 `time` 扩展，已安装 Pendulum 3 的应用继续使用原对象。

本轮优化了等差序列最值、时间戳转换、日志提取和文件枚举。修复大整数精度、临时正则模式、量化模型和翻译结果处理，详见[候选版修订](docs/升级历史/第二代.md)。

**先核查 eRequests.delete。** 该接口现在会发出真正的删除请求。其他关键差异、已知限制和降级方式见[第二代迁移指南](docs/升级历史/第二代.md)。

## 1.3.13

[Git 标签](https://github.com/duolabmeng6/pyefun/tree/1.3.13) · [PyPI 发行物](https://pypi.org/project/pyefun/1.3.13/)

[重构前快照](https://github.com/duolabmeng6/pyefun/tree/old_20261219) 还包括发布之后的源码变更。
