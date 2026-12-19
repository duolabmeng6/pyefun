"""演示 .env 文本插值与覆盖，仅使用内存中的示例数据。"""

import os
from unittest.mock import patch

from pyefun import 取环境变量, 环境变量_从文本中加载至系统, 环境变量_从文本中解析


def main() -> None:
    示例 = "PYEFUN_NAME=pyefun\nPYEFUN_MESSAGE=hello ${PYEFUN_NAME}"
    更新 = "PYEFUN_NAME=goefun"
    合并 = {**环境变量_从文本中解析(示例), **环境变量_从文本中解析(更新)}
    with patch.dict(os.environ):
        环境变量_从文本中加载至系统(示例)
        print("插值符合预期", 取环境变量("PYEFUN_MESSAGE") == "hello pyefun")
        环境变量_从文本中加载至系统(更新)
        print("覆盖符合预期", 取环境变量("PYEFUN_NAME") == 合并["PYEFUN_NAME"])


if __name__ == "__main__":
    main()
