"""逐段运行受维护的离线 Python 示例。每段使用独立的名称空间。"""

import re
from pathlib import Path

import pytest

根目录 = Path(__file__).resolve().parents[1]
文档 = [
    根目录 / "README.md",
    根目录 / "docs" / "函数手册" / "函数总索引.md",
    根目录 / "docs" / "函数手册" / "数据处理.md",
    *sorted((根目录 / "docs" / "使用教程").glob("*.md")),
    根目录 / "docs" / "升级历史" / "第二代.md",
]


@pytest.mark.parametrize("文件", 文档, ids=lambda p: p.stem)
def test_教程示例(文件, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    示例 = re.findall(r"^```python\n(.*?)^```", 文件.read_text(encoding="utf-8"), re.M | re.S)
    assert 示例, f"{文件.name} 缺少可执行的示例"
    for 源码 in 示例:
        exec(compile(源码, str(文件), "exec"), {})
