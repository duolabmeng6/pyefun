"""逐段运行教程和手册中的离线示例。每段使用独立的工作目录和名称空间。"""

import doctest
import re
import shlex
from pathlib import Path

import pytest
from packaging.requirements import Requirement

from scripts.check_dist import MINIMAL, PROJECT, install_targets

根目录 = Path(__file__).resolve().parents[1]
文档 = [
    根目录 / "README.md",
    *sorted((根目录 / "docs" / "使用教程").glob("*.md")),
    根目录 / "docs" / "升级历史" / "第二代.md",
]
手册目录 = 根目录 / "docs" / "函数手册"
扩展教程 = (根目录 / "docs" / "使用教程" / "扩展.md").read_text("utf-8")


def test_扩展表覆盖每个选装组且不重复():
    表格 = 扩展教程.split("## 完整选装组\n", 1)[1].split("\n## ", 1)[0]
    选装名 = re.findall(r"^\|[^|]+\|\s*`?([a-z0-9][a-z0-9_.-]*)`?\s*\|", 表格, re.M)
    assert sorted(选装名) == sorted(PROJECT["optional-dependencies"])


def test_教程和手册引用的选装名可用():
    for 文件 in [*文档, *手册目录.glob("*.md")]:
        正文 = 文件.read_text("utf-8")
        for 引用 in re.findall(r"(?:pyefun|\.)\[([\w, -]+)\]", 正文):
            未知 = {名称.strip() for 名称 in 引用.split(",")} - PROJECT[
                "optional-dependencies"
            ].keys()
            assert not 未知, (文件.name, 未知)


def test_按用途安装命令与独立安装检查一致():
    小节 = 扩展教程.split("## 按用途安装\n", 1)[1].split("\n## ", 1)[0]
    命令 = re.findall(r"^\|[^|]+\|\s*`([^`]+)`\s*\|", 小节, re.M)
    实际 = []
    for 行 in 命令:
        参数 = shlex.split(行)
        assert 参数[:5] == ["python", "-m", "pip", "install", "pyefun"]
        实际.append(frozenset(map(Requirement, 参数[5:])))
    预期 = {
        frozenset(map(Requirement, install_targets(Path("示例.whl"), 用例)[1:])) for 用例 in MINIMAL
    }
    assert len(实际) == len(MINIMAL)
    assert set(实际) == 预期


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
