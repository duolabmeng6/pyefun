"""静态检查导入阶段，随后在隔离的工作目录中按非主程序名加载已审查的示例。"""

import ast
import runpy
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

项目 = Path(__file__).resolve().parents[2]
示例 = sorted((项目 / "示例代码").rglob("*.py"))


@given(
    st.booleans(), st.permutations(["pyefun", "pyefun.时间", "pyefun.核心易函数支持库.时间统计"])
)
@example(False, ["pyefun", "pyefun.时间", "pyefun.核心易函数支持库.时间统计"])
@example(True, ["pyefun.核心易函数支持库.时间统计", "pyefun.时间", "pyefun"])
@settings(max_examples=12, deadline=None)
def test_计时入口不依赖ubelt或其旧子模块(仅有父包, 顺序):
    """用隔离解释器分别模拟未安装 ubelt 和已安装但没有 timerit 的环境。"""
    脚本 = """
import sys
from importlib import import_module
from types import ModuleType

sys.path.insert(0, sys.argv[1])
if sys.argv[2] == "1":
    父包 = ModuleType("ubelt")
    父包.__path__ = []
    sys.modules["ubelt"] = 父包
入口 = [import_module(名称) for 名称 in sys.argv[3:]]
for 模块 in 入口:
    assert 模块.时间统计 is 入口[0].时间统计
    assert type(模块.计时器()) is 入口[0].时间统计
assert "ubelt.timerit" not in sys.modules
"""
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-B",
            "-X",
            "utf8",
            "-c",
            脚本,
            str(项目),
            str(int(仅有父包)),
            *顺序,
        ],
        check=True,
        timeout=20,
    )


class _导入阶段(ast.NodeTransformer):
    """保留类体、函数默认值、注解、装饰器和主程序判断的 else 分支。"""

    def visit_FunctionDef(self, 节点):
        节点.body = []
        return self.generic_visit(节点)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_If(self, 节点):
        if ast.unparse(节点.test) == "__name__ == '__main__'":
            节点.body = []
        return self.generic_visit(节点)


def _静态审查():
    """静态检查显式调用及装饰器，第三方模块内部的行为不在此检查范围内。"""
    assert 示例, "没有找到待审查的示例"
    编译器 = 项目 / "pyefun/编译器"
    已审查 = {
        项目 / "示例代码/浏览器操作/_本地页面.py": {"contextmanager"},
        项目 / "示例代码/python_class_test.py": {"人类()", "property", "颜色.setter"},
        项目 / "示例代码/测试中文错误提示.py": {"异常处理返回类型逻辑型"},
        编译器 / "编译器.py": {
            "编译器配置类()",
            "日志类()",
            "staticmethod(print)",
            "Lock()",
            "异常处理返回类型逻辑型",
        },
    }
    待审查 = []
    for 路径 in [*示例, 编译器 / "__init__.py", 编译器 / "编译器.py"]:
        语法树 = ast.parse(路径.read_text(encoding="utf-8"), filename=str(路径))
        for 节点 in ast.walk(_导入阶段().visit(语法树)):
            if 路径 in 示例 and isinstance(节点, (ast.Import, ast.ImportFrom)):
                模块 = (
                    [节点.module]
                    if isinstance(节点, ast.ImportFrom)
                    else [项.name for 项 in 节点.names]
                )
                for 名称 in 模块:
                    assert 名称 and 名称.split(".")[0] in sys.stdlib_module_names | {
                        "requests",
                        "pyefun",
                    }, 路径
            检查项 = [节点] if isinstance(节点, ast.Call) else getattr(节点, "decorator_list", [])
            for 调用 in 检查项:
                if ast.unparse(调用) not in 已审查.get(路径, set()):
                    待审查.append((路径.relative_to(项目).as_posix(), 调用.lineno))
    assert not 待审查, 待审查


def test_示例与编译器导入阶段没有未经复核的调用():
    _静态审查()


@given(st.permutations(示例), st.text(alphabet="abc中文0123", min_size=1, max_size=10))
@settings(max_examples=6, deadline=None)
def test_以任意非主程序名导入示例不启动任务或写入文件(顺序, 后缀):
    _静态审查()
    禁止 = Mock(side_effect=AssertionError("示例导入阶段禁止外部操作"))
    原打开 = open

    def 只读打开(file, mode="r", *args, **kwargs):
        if set(mode) & set("wax+"):
            禁止()
        return 原打开(file, mode, *args, **kwargs)

    with TemporaryDirectory() as 临时, pytest.MonkeyPatch.context() as 隔离:
        隔离.chdir(临时)
        隔离.setattr(sys, "dont_write_bytecode", True)
        for 接口 in (
            "requests.Session.request",
            "socket.socket.connect",
            "socket.getaddrinfo",
            "threading.Thread.start",
            "multiprocessing.process.BaseProcess.start",
            "subprocess.Popen",
            "os.system",
            "os.open",
        ):
            隔离.setattr(接口, 禁止)
        隔离.setattr("builtins.open", 只读打开)
        隔离.setattr("io.open", 只读打开)
        输出 = StringIO()
        with redirect_stdout(输出), redirect_stderr(输出):
            for 序号, 路径 in enumerate(顺序):
                名称 = f"示例_{后缀}_{序号}"
                assert runpy.run_path(str(路径), run_name=名称)["__name__"] == 名称
                禁止.assert_not_called()
                assert 输出.getvalue() == "", 路径
                assert not list(Path(临时).iterdir()), 路径
