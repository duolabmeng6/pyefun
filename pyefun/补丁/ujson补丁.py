"""为历史程序提供显式的进程级 JSON 替换。通常应直接导入 ujson。"""

import json


def 补丁json() -> None:
    """将标准库 json.dumps 与 json.loads 替换为 ujson。调用后会影响其他模块。

    两个库的参数和输出格式有差异。仅用于明确需要此兼容行为的独立进程。
    """
    import ujson

    json.dumps = ujson.dumps
    json.loads = ujson.loads
