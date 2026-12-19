"""逐段运行教程和手册中的离线示例。每段使用独立的工作目录和名称空间。"""

import doctest
import re
from pathlib import Path

import pytest

根目录 = Path(__file__).resolve().parents[1]
文档 = [
    根目录 / "README.md",
    *sorted((根目录 / "docs" / "使用教程").glob("*.md")),
    根目录 / "docs" / "升级历史" / "第二代.md",
]
手册目录 = 根目录 / "docs" / "函数手册"


def 收集示例():
    for 文件 in [*文档, *sorted(手册目录.glob("*.md"))]:
        正文 = 文件.read_text(encoding="utf-8")
        片段 = list(re.finditer(r"^```(python|pycon)\n(.*?)^```", 正文, re.M | re.S))
        if 文件 in 文档 or 文件.stem in {"函数总索引", "数据处理"}:
            assert 片段, f"{文件.name} 缺少可执行的示例"
        for 匹配 in 片段:
            行号 = 正文.count("\n", 0, 匹配.start(2)) + 1
            yield pytest.param(文件, 行号, *匹配.groups(), id=f"{文件.stem}-{行号}")


@pytest.mark.parametrize("文件, 行号, 语言, 源码", list(收集示例()))
def test_教程示例(文件, 行号, 语言, 源码, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    if 语言 == "pycon":
        示例 = doctest.DocTestParser().get_doctest(源码, {}, 文件.stem, str(文件), 行号 - 1)
        assert 示例.examples
        doctest.DebugRunner().run(示例)
    else:
        exec(compile("\n" * (行号 - 1) + 源码, str(文件), "exec"), {})
