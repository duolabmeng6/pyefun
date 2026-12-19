"""从 wxPython 接口存根提取方法签名，生成可供人工翻译的包装代码。"""

import ast
from pathlib import Path


def 生成包装代码(源码: str, 类名: str = "ListCtrl") -> str:
    """静态分析普通实例方法，跳过构造方法和私有方法，不执行输入代码。"""
    模块 = ast.parse(源码)
    目标类 = next(
        (项 for 项 in 模块.body if isinstance(项, ast.ClassDef) and 项.name == 类名), None
    )
    if 目标类 is None:
        raise ValueError(f"未找到类 {类名}")

    结果 = []
    for 方法 in 目标类.body:
        if not isinstance(方法, ast.FunctionDef) or 方法.name.startswith("_"):
            continue
        参数 = 方法.args
        位置 = [*参数.posonlyargs, *参数.args]
        if not 位置 or 位置[0].arg != "self":
            continue
        调用 = [参数项.arg for 参数项 in 位置[1:]]
        if 参数.vararg:
            调用.append("*" + 参数.vararg.arg)
        调用.extend(f"{项.arg}={项.arg}" for 项 in 参数.kwonlyargs)
        if 参数.kwarg:
            调用.append("**" + 参数.kwarg.arg)
        结果.append(f"def ____{方法.name}({ast.unparse(参数)}):")
        if 文档 := ast.get_docstring(方法):
            结果.append(f"    {文档!r}")
        结果.append(f"    return super().{方法.name}({', '.join(调用)})\n")
    return "\n".join(结果)


def 从文件生成(文件路径: Path, 复制到剪贴板: bool = False) -> str:
    """仅在明确请求时覆盖剪贴板，不改动输入文件。"""
    内容 = 生成包装代码(文件路径.read_text(encoding="utf-8"))
    if 复制到剪贴板:
        from pyefun.模块.剪切板操作 import 置剪辑板文本

        置剪辑板文本(内容)
    return 内容


if __name__ == "__main__":
    print(生成包装代码("class ListCtrl:\n    def InsertItem(self, index, label=''): ..."))
