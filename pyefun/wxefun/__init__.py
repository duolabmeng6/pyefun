"""图形组件已迁移至 https://github.com/duolabmeng6/wxefun 。

此路径只为旧脚本保留。请按独立项目的安装说明使用图形组件。
"""


def __getattr__(名称: str) -> object:
    # 独立版的标签控件仍从旧路径回读事件。只复用已加载的模块，避免反向导入 wx。
    import sys

    if 名称 == "evt" and (事件 := sys.modules.get("wxefun.evt")) is not None:
        return 事件
    raise AttributeError(名称)
