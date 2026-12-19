"""需有本地 Git 历史。只读修复前后的文件名和语法树，不导入旧组件或发布脚本。"""

import ast
import inspect
import subprocess
from functools import cache
from pathlib import Path

from hypothesis import example, given
from hypothesis import strategies as st

根 = Path(__file__).resolve().parents[2]
组件 = "pyefun/wxefun/component"


@cache
def 源码树(版本, 文件):
    源码 = subprocess.check_output(["git", "show", f"{版本}:{文件}"], cwd=根)
    return ast.parse(源码, filename=文件)


def test_按钮模块大小写与公开类名严格一致():
    版本 = "07ee167de9073020d400e2a7afa54781697b8799"
    定义 = 源码树(版本, f"{组件}/Button.py")
    assert any(isinstance(n, ast.ClassDef) and n.name == "Button" for n in 定义.body)
    for 提交, 预期 in [(版本 + "^", ["button.py"]), (版本, ["Button.py"])]:
        文件 = subprocess.check_output(["git", "ls-tree", "--name-only", f"{提交}:{组件}"], cwd=根)
        assert [x for x in 文件.decode().splitlines() if x.lower() == "button.py"] == 预期


def test_两类单选事件的全部名称绑定():
    版本 = "44ea2b0824fe758c1a3e905f753d5addb5dbd49b"
    期望 = {"单选框被点击": "wx.EVT_RADIOBOX", "单选框按钮被点击": "wx.EVT_RADIOBUTTON"}
    for 提交 in [版本 + "^", 版本]:
        事件 = next(
            n
            for n in 源码树(提交, "pyefun/wxefun/evt.py").body
            if isinstance(n, ast.ClassDef) and n.name == "事件"
        )
        绑定 = {
            ast.unparse(n.targets[0]): ast.unparse(n.value)
            for n in 事件.body
            if isinstance(n, ast.Assign)
        }
        for 名称, 常量 in 期望.items():
            assert (绑定.get(名称) == 常量) == (提交 == 版本)


@cache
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


@given(st.integers(), st.text(), st.integers(-1, 2**31 - 1))
@example(0, "", 0)
def test_插入表项仅省略图片时使用负一(索引, 文本, 图片):
    版本 = "9093815bc595287fa5b6f9d97619d94a23423629"
    for 提交, 缺省 in [(版本 + "^", 0), (版本, -1)]:
        接口 = 插入签名(提交)
        省略 = 接口.bind(None, 索引, 文本)
        省略.apply_defaults()
        assert 省略.args == (None, 索引, 文本, 缺省)
        assert 接口.bind(None, 索引, 文本, 图片索引=图片).args == (None, 索引, 文本, 图片)


def test_旧发布入口显式导入所用客户端():
    版本 = "4ddc0a39920ac6ed614ca715fb206fe5eaa98e91"
    for 提交 in [版本 + "^", 版本]:
        树 = 源码树(提交, "run_tags_add.py")
        assert any(
            isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "Github"
            for n in ast.walk(树)
        )
        绑定 = {
            a.asname or a.name
            for n in 树.body
            if isinstance(n, ast.ImportFrom) and n.module == "github"
            for a in n.names
            if a.name == "Github"
        }
        assert ("Github" in 绑定) == (提交 == 版本)
