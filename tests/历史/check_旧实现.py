"""只读本地 Git 历史的文件名、语法树和选定语句，不导入旧组件或发布脚本。"""

import ast
import inspect
import subprocess
from functools import cache
from pathlib import Path

import pytest
from hypothesis import example, given
from hypothesis import strategies as st
from packaging.version import Version

根 = Path(__file__).resolve().parents[2]
组件 = "pyefun/wxefun/component"


@cache
def 源码树(版本, 文件):
    源码 = subprocess.check_output(["git", "show", f"{版本}:{文件}"], cwd=根)
    return ast.parse(源码, filename=文件)


def test_移除根包直接导入的四个ubelt依赖点():
    """区分 932e77b 的导入隔离和 b20bc31 早先仅更换 Timerit 导入路径的改动。"""
    版本 = "932e77b57c4be1fcbbda90702815b4615d6ef3dc"
    旧模块 = {"pyefun.cacheUtil", "pyefun.commonlyUtil", "pyefun.progiterUtil", "pyefun.timeUtil"}
    候选 = 旧模块 | {"pyefun.ubelt.timerit"}
    for 提交 in [版本 + "^", 版本]:
        入口 = {
            节点.module
            for 节点 in 源码树(提交, "pyefun/__init__.py").body
            if isinstance(节点, ast.ImportFrom)
        }
        文件 = subprocess.check_output(
            [
                "git",
                "grep",
                "--no-color",
                "-l",
                "-E",
                r"^(from|import) ubelt(\.| |$)",
                提交,
                "--",
                *(名称.replace(".", "/") + ".py" for 名称 in sorted(候选)),
            ],
            cwd=根,
        )
        依赖 = {
            行.split(":", 1)[1].removesuffix(".py").replace("/", ".")
            for 行 in 文件.decode().splitlines()
        }
        assert "pyefun.timeUtil" in 入口
        assert 入口 & 依赖 == (set() if 提交 == 版本 else 旧模块)
        assert ("pyefun.ubelt.timerit" in 依赖) == (提交 == 版本)


def test_按钮模块大小写与公开类名严格一致():
    版本 = "07ee167de9073020d400e2a7afa54781697b8799"
    定义 = 源码树(版本, f"{组件}/Button.py")
    assert any(isinstance(n, ast.ClassDef) and n.name == "Button" for n in 定义.body)
    for 提交, 预期 in [(版本 + "^", ["button.py"]), (版本, ["Button.py"])]:
        文件 = subprocess.check_output(["git", "ls-tree", "--name-only", f"{提交}:{组件}"], cwd=根)
        清单 = set(文件.decode().splitlines())
        assert [x for x in 清单 if x.lower() == "button.py"] == 预期
        依赖 = {
            f"{n.module}.py"
            for n in 源码树(提交, f"{组件}/__init__.py").body
            if isinstance(n, ast.ImportFrom) and n.level == 1
        }
        # 用 Git 路径逐一匹配，结果不受本机文件系统是否区分大小写影响。
        assert len(依赖) == 30
        assert 依赖 - 清单 == (set() if 提交 == 版本 else {"Button.py"})


def test_两类单选事件的全部名称绑定():
    版本 = "44ea2b0824fe758c1a3e905f753d5addb5dbd49b"
    旧名 = {"无线电箱被点击": "wx.EVT_RADIOBOX", "单选按钮被点击": "wx.EVT_RADIOBUTTON"}
    新名 = {"单选框被点击": "wx.EVT_RADIOBOX", "单选框按钮被点击": "wx.EVT_RADIOBUTTON"}
    别名 = {"选项被单击": "wx.EVT_RADIOBOX", "状态被改变": "wx.EVT_RADIOBUTTON"}
    for 提交 in [版本 + "^", 版本]:
        事件 = next(
            n
            for n in 源码树(提交, "pyefun/wxefun/evt.py").body
            if isinstance(n, ast.ClassDef) and n.name == "事件"
        )
        绑定 = {
            ast.unparse(n.targets[0]): ast.unparse(n.value)
            for n in 事件.body
            if isinstance(n, ast.Assign) and ast.unparse(n.value) in 别名.values()
        }
        assert 绑定 == 别名 | (新名 if 提交 == 版本 else 旧名)


def 插入签名(提交):
    树 = 源码树(提交, f"{组件}/ListCtrl.py")
    方法 = next(n for n in ast.walk(树) if isinstance(n, ast.FunctionDef) and n.name == "插入表项")
    assert len(方法.body) == 1
    assert ast.unparse(方法.body[0]) == "return self.插入项目(索引, 项目文本, 图片索引)"
    默认 = [inspect.Parameter.empty] * (len(方法.args.args) - len(方法.args.defaults))
    默认.extend(ast.literal_eval(n) for n in 方法.args.defaults)
    return inspect.Signature(
        [
            inspect.Parameter(参数.arg, inspect.Parameter.POSITIONAL_OR_KEYWORD, default=值)
            for 参数, 值 in zip(方法.args.args, 默认, strict=True)
        ]
    )


@pytest.fixture(scope="module")
def 插入接口():
    """在 Hypothesis 对单个例子计时前读完 Git 历史。"""
    版本 = "9093815bc595287fa5b6f9d97619d94a23423629"
    return (插入签名(版本 + "^"), 0), (插入签名(版本), -1)


@given(st.integers(), st.text(), st.integers(-1, 2**31 - 1))
@example(0, "", 0)
def test_插入表项仅省略图片时使用负一(插入接口, 索引, 文本, 图片):
    for 接口, 缺省 in 插入接口:
        省略 = 接口.bind(None, 索引, 文本)
        省略.apply_defaults()
        assert 省略.args == (None, 索引, 文本, 缺省)
        assert 接口.bind(None, 索引, 文本, 图片索引=图片).args == (None, 索引, 文本, 图片)


def _标签脚本片段(提交, 模式):
    """只提取指定语法片段，客户端调用截到左括号，不取实参或其他配置。"""
    行 = subprocess.check_output(
        ["git", "grep", "--no-color", "-h", "-o", "-E", 模式, 提交, "--", "run_tags_add.py"],
        cwd=根,
    )
    return [片段.strip() for 片段 in 行.decode().splitlines()]


def test_旧发布入口补回客户端导入后随自动标签工作流移除():
    版本 = "4ddc0a39920ac6ed614ca715fb206fe5eaa98e91"
    for 提交 in [版本 + "^", 版本]:
        片段 = _标签脚本片段(提交, r"^from github import Github|^[[:blank:]]*g = Github\(")
        assert "g = Github(" in 片段
        assert ("from github import Github" in 片段) == (提交 == 版本)
    移除 = "c8c5ddc81ae5ad2b767b8062154050c4bd82ca20"
    文件 = ["run_tags_add.py", ".github/workflows/auto_tag.yml"]
    删除 = subprocess.check_output(
        ["git", "diff", "--name-only", "--diff-filter=D", 移除 + "^", 移除, "--", *文件],
        cwd=根,
    )
    assert set(删除.decode().splitlines()) == set(文件)


@pytest.fixture(scope="module")
def _核对旧标签公式():
    """每轮测试只读一次旧提交，确认排序键、字段和顺序与下方模型相符。"""
    版本 = "f76933aebe3a8ce2e6098f8526a5bd9a47533ed9"
    for 提交 in [版本 + "^", 版本]:
        行 = _标签脚本片段(
            提交,
            r"^[[:blank:]]*(tag_value = .*|'tagint': tag_value|tags_dict\.(sort|reverse)\(.*\))$",
        )
        assert 行[-3:] == [
            "'tagint': tag_value",
            "tags_dict.sort(key=lambda student: student['tagint'])",
            "tags_dict.reverse()",
        ]
        预期 = ["tag_value = int(''.join(tag.split('.')))"]
        if 提交 == 版本:
            预期.append("tag_value = tag_value * 10 ** (10 - len(str(tag_value)))")
        assert ast.unparse(ast.parse("\n".join(行[:-3]))).splitlines() == 预期


def _历史比较键(版本号):
    """独立推导变更前后的比较键。正数在十位以内时，缩放等价于向右补零。"""
    位串 = 版本号.replace(".", "")
    assert 1 <= len(位串) <= 10 and 位串[0] != "0"
    return int(位串), 位串.ljust(10, "0")


@pytest.mark.usefixtures("_核对旧标签公式")
@given(st.integers(1, 999), st.integers(0, 8), st.integers(10, 99999), st.integers(0, 9))
@example(1, 2, 22, 1)
def test_次版本递增而补丁位数减少时补零修复了排序(主, 次, 长补丁, 短补丁):
    低 = f"{主}.{次}.{长补丁}"
    高 = f"{主}.{次 + 1}.{短补丁}"
    assert Version(低) < Version(高)
    旧低, 新低 = _历史比较键(低)
    旧高, 新高 = _历史比较键(高)
    assert 旧低 > 旧高 and 新低 < 新高


@pytest.mark.usefixtures("_核对旧标签公式")
@given(st.integers(1, 999), st.integers(1, 9), st.integers(1, 5))
@example(1, 2, 1)
@example(999, 9, 5)
def test_补丁进位后补零仍会错序且与其他次版本同键(主, 次, 位数):
    进位 = 10**位数
    低 = f"{主}.{次}.{进位 - 1}"
    高 = f"{主}.{次}.{进位}"
    另一个次版本 = f"{主}.{次}1.0"
    assert Version(低) < Version(高) < Version(另一个次版本)
    旧低, 新低 = _历史比较键(低)
    旧高, 新高 = _历史比较键(高)
    assert 旧低 < 旧高 and 新低 > 新高
    assert 新高 == _历史比较键(另一个次版本)[1]
