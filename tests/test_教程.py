"""逐段运行教程和手册中的离线示例。每段使用独立的工作目录和名称空间。"""

import re
import shlex
from pathlib import Path

import pytest
from packaging.requirements import Requirement

from scripts.check_dist import MINIMAL, PROJECT, install_targets
from tests.集成.check_选装 import 手册目录, 收集示例, 文档, 文档示例

根目录 = Path(__file__).resolve().parents[1]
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


@pytest.mark.parametrize(
    ("首行", "预期"),
    [
        ("from pyefun import *", "base"),
        ('print("pyefun[time]")', "base"),
        ("# 可通过 pyefun[excel] 安装。", "excel"),
        (">>> # 本例使用 pyefun[text] 中的 pypinyin。", "text"),
    ],
)
def test_仅按首行注释选择示例环境(首行, 预期):
    示例 = 文档示例(Path("演示.md"), 1, "python", 首行 + "\n# pyefun[tools]")
    assert 示例.安装组 == 预期


@pytest.mark.parametrize("示例", list(收集示例()), ids=lambda x: f"{x.文件.stem}-{x.行号}")
def test_教程示例(示例):
    assert 示例.安装组 == "base" or 示例.安装组 in PROJECT["optional-dependencies"]
    示例.运行()
