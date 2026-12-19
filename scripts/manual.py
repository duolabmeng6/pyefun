"""从项目源文件生成中文函数手册。只解析 AST，不导入或执行被记录的代码。"""

from __future__ import annotations

import argparse
import ast
import html
import re
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "函数手册"
INDEX = "函数总索引.md"
STAMP = "<!-- 由 scripts/manual.py 生成，请在源码中维护接口文档。 -->"
DOMAINS = ("基础", "文本", "文件", "时间", "数据处理", "网络", "并发", "系统")
CORE = ("核心支持库", "核心易函数支持库")
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
Function = ast.FunctionDef | ast.AsyncFunctionDef
Declaration = Function | ast.ClassDef

# 翻译目录名，保留用于导入的真实模块路径。
LABELS = {
    "excel": "Excel 表格",
    "ffmpeg": "音视频处理",
    "seleniumUtil": "浏览器自动化",
    "wxefun": "窗口组件兼容入口",
    "模块": "独立工具",
    "阿里云SDK": "阿里云服务",
}
# 防止把意外写在文档字符串里的凭据示例直接发布。
SENSITIVE = re.compile(
    r"""(?ix) (?:password|secret|api[_-]?key|token|密码|密钥)\s*[:=]\s*["'][^"']+["']
    | https?://[^/\s]+:[^/\s]+@ | -----BEGIN\ [A-Z\ ]*PRIVATE\ KEY-----"""
)


@dataclass
class Module:
    name: str
    tree: ast.Module
    package: bool

    def declarations(self) -> list[Declaration]:
        """保留实现文件内的公开声明。导入或第三方动态对象不重复展开。"""
        return [
            node
            for node in self.tree.body
            if isinstance(node, (*FUNCTIONS, ast.ClassDef)) and not node.name.startswith("_")
        ]

    def exports(self) -> list[str]:
        """只读静态 __all__ 名称，跳过表达式以及运行时赋值。"""
        for node in self.tree.body:
            if not isinstance(node, ast.Assign) or not isinstance(
                node.value, (ast.List, ast.Tuple)
            ):
                continue
            if any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
                return [
                    x.value
                    for x in node.value.elts
                    if isinstance(x, ast.Constant)
                    and isinstance(x.value, str)
                    and x.value.isidentifier()
                ]
        return []


def modules() -> dict[str, Module]:
    """文件按 Python 路径排序，以便不同平台生成相同内容。"""
    result = {}
    for path in sorted((ROOT / "pyefun").rglob("*.py"), key=lambda p: p.as_posix()):
        if path.name.lower().endswith("_test.py") or path.name.startswith("test_"):
            continue
        package = path.name == "__init__.py"
        relative = (path.parent if package else path.with_suffix("")).relative_to(ROOT)
        name = ".".join(relative.parts)
        result[name] = Module(name, ast.parse(path.read_bytes(), filename=str(path)), package)
    return result


def group_modules(sources: dict[str, Module]) -> dict[str, list[Module]]:
    """从领域包的显式导入推导实现模块归属，未归类的新模块仍会被收录。"""
    owners = {}
    for name in DOMAINS:
        for node in sources[f"pyefun.{name}"].tree.body:
            if isinstance(node, ast.ImportFrom) and node.level == 2 and node.module:
                if node.module.split(".")[0] in CORE:
                    owners[f"pyefun.{node.module}"] = name

    groups = defaultdict(list)
    for name, module in sources.items():
        if name == "pyefun" or name in {f"pyefun.{p}" for p in CORE}:
            continue
        if name.rsplit(".", 1)[-1].startswith("_"):
            continue  # 私有实现仍扫描计数，不为其生成可供导入的公开入口。
        group = owners.get(name, name.split(".")[1])
        groups[group].append(module)
    return groups


def methods(cls: ast.ClassDef) -> list[Function]:
    return [
        node
        for node in cls.body
        if isinstance(node, FUNCTIONS)
        and (
            not node.name.startswith("_")
            or node.name in {"__init__", "__enter__", "__exit__", "__call__"}
        )
    ]


def signature(fn: Function) -> str:
    """保留位置参数、仅关键字参数、变长参数和标注，任何默认值统一显示为省略号。"""
    args = deepcopy(fn.args)
    args.defaults = [ast.Constant(value=...) for _ in args.defaults]
    args.kw_defaults = [None if v is None else ast.Constant(value=...) for v in args.kw_defaults]
    prefix = "async " if isinstance(fn, ast.AsyncFunctionDef) else ""
    result = f"{prefix}{fn.name}({ast.unparse(args)})"
    if fn.returns:
        result += f" -> {ast.unparse(fn.returns)}"
    return result


def documentation(node: ast.Module | Declaration) -> str:
    """保留源文档的多行用法与缩进，避免 HTML 或示例文字改变手册结构。"""
    doc = ast.get_docstring(node) or ""
    if SENSITIVE.search(doc):
        raise ValueError(f"发现疑似凭据，请检查 {getattr(node, 'name', '模块')} 的文档字符串")
    first, _, rest = doc.partition("\n")
    text = html.escape(first, quote=False)
    if rest.strip():
        text += f"\n\n````text\n{rest.strip(chr(10))}\n````"
    return text


def function_entry(fn: Function, owner: str = "") -> str:
    """区分同名属性的读取和写入方法。"""
    flags = {
        "property": "读属性",
        "setter": "写属性",
        "deleter": "删除属性",
        "classmethod": "类方法",
        "staticmethod": "静态方法",
    }
    label = ""
    for decorator in fn.decorator_list:
        name = ast.unparse(decorator).split(".")[-1]
        if name in flags:
            label = f"（{flags[name]}）"
    title = f"#### {owner}.{fn.name}" if owner else f"### {fn.name}"
    parts = [title + label, f"`{signature(fn)}`"]
    doc = documentation(fn)
    if doc:
        parts.append(doc)
    elif fn.name != "__init__":
        parts.append("此声明尚无独立文档字符串。")
    return "\n\n".join(parts)


def chapter(group: str, items: list[Module]) -> str:
    """每个领域或扩展生成一卷，保留实现路径、函数、类、方法和文档字符串。"""
    lines = [
        STAMP,
        f"# {LABELS.get(group, group)}",
        "[返回函数总索引](函数总索引.md)",
        "签名中的 `=...` 表示参数可以省略。方法保留 `self` 和 `cls`，通过实例或类调用时无需手动传入。",
    ]
    if group not in DOMAINS:
        lines.append(
            "本卷记录扩展源码。部分接口需要选装库、特定平台、外部工具或服务授权，收录不代表已完成真实环境验证。"
        )
    defined = {obj.name for module in items for obj in module.declarations()}
    for module in items:
        lines.append(f"## {module.name}")
        doc = documentation(module.tree)
        if doc:
            lines.append(doc)
        declarations = module.declarations()
        if not declarations:
            exported = module.exports()
            if exported:
                extra = [name for name in exported if name not in defined]
                summary = f"此入口显式导出 {len(exported)} 个名称。"
                if extra:
                    summary += "其他导出项包括 " + "、".join(f"`{x}`" for x in extra) + "。"
                lines.append(summary)
            else:
                lines.append("此模块没有直接声明公开函数或类，动态导入与第三方接口不在此展开。")
        for obj in declarations:
            if isinstance(obj, ast.ClassDef):
                lines.append(f"### 类 {obj.name}")
                lines.append(documentation(obj) or "此类尚无独立文档字符串。")
                lines.extend(function_entry(fn, obj.name) for fn in methods(obj))
            else:
                lines.append(function_entry(obj))
    return "\n\n".join(lines) + "\n"


def index(sources: dict[str, Module], groups: dict[str, list[Module]]) -> str:
    """索引按用途列主入口和扩展，链接使用 GitHub 与 MkDocs 均支持的相对路径。"""
    lines = [
        STAMP,
        "# 函数总索引",
        "按任务选分册，或搜索中文函数名。分册保留原有模块路径、参数名、类型标注和中文说明，包含类的构造方法及公开方法。",
        '```python\nfrom pyefun.文本 import 取文本中间\n\nassert 取文本中间("123abc123", 3, 3) == "abc"\n```',
        "## 核心领域",
    ]
    for name in ("pyefun", *(f"pyefun.{p}" for p in CORE)):
        lines.append(f"`{name}`　{documentation(sources[name].tree)}")
    for title, names in (
        ("", DOMAINS),
        ("扩展和兼容模块", sorted(set(groups) - set(DOMAINS))),
    ):
        if title:
            lines.append(f"## {title}")
            lines.append("扩展按需导入。请结合依赖声明与开发日志核对平台、授权和验证范围。")
        table = ["| 分册 | 包入口 | 功能 |", "| --- | --- | --- |"]
        for group in names:
            package = sources.get(f"pyefun.{group}")
            summary = documentation(package.tree).split("\n")[0] if package else ""
            summary = summary.replace("|", "&#124;")
            table.append(
                f"| [{LABELS.get(group, group)}]({group}.md) | `pyefun.{group}` | {summary} |"
            )
        lines.append("\n".join(table))
    lines.extend(
        [
            "## 按名称查找",
            "下面列出实现模块中定义的函数和类。类名后列出公开成员，属性的读取和写入在分册内分别说明。",
        ]
    )
    for group in [*DOMAINS, *sorted(set(groups) - set(DOMAINS))]:
        entries = []
        for module in groups[group]:
            declarations = module.declarations()
            if not declarations and module.package:
                continue
            names = [f"`{x.name}`" for x in declarations]
            details = "、".join(names) or "参见分册中的导入说明"
            entries.append(f"- `{module.name}`　{details}")
            for cls in declarations:
                if isinstance(cls, ast.ClassDef):
                    members = dict.fromkeys(
                        x.name for x in methods(cls) if not x.name.startswith("_")
                    )
                    if members:
                        entries.append(
                            f"    - `{cls.name}`　" + "、".join(f"`{x}`" for x in members)
                        )
        if entries:
            lines.append(f"### [{LABELS.get(group, group)}]({group}.md)")
            lines.append("\n".join(entries))
    lines.extend(
        [
            "## 维护说明",
            f"此索引扫描了 {len(sources)} 个 Python 模块和包入口。通过 AST 读取非测试文件中的顶层公开定义，"
            "不加载扩展、不执行示例，也不展开继承成员、动态生成接口或外部库。"
            "静态签名中的默认值统一显示为 `...`，实际值和装饰器行为请查对应版本源码与帮助。",
            "先按[维护手册](../开发规范/维护手册.md)修改源码签名和文档字符串，再从仓库根目录运行以下命令。"
            "手册由脚本维护，请勿直接修改生成文件。不要在文档字符串中填写真实账号、配置或凭据。",
            "```bash\npython scripts/manual.py\npython scripts/manual.py --check\n```",
        ]
    )
    return "\n\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只检查手册是否与源码一致")
    options = parser.parse_args()
    sources = modules()
    groups = group_modules(sources)
    pages = {f"{name}.md": chapter(name, items) for name, items in groups.items()}
    pages[INDEX] = index(sources, groups)
    if not options.check:
        OUTPUT.mkdir(parents=True, exist_ok=True)
    changed = []
    for name, content in pages.items():
        path = OUTPUT / name
        existing = path.read_text(encoding="utf-8") if path.exists() else None
        if existing == content:
            continue
        changed.append(name)
        if not options.check:
            if existing is not None and not existing.startswith(STAMP):
                raise ValueError(f"拒绝覆盖手写文档 {name}")
            path.write_text(content, encoding="utf-8", newline="\n")
    for path in OUTPUT.glob("*.md"):
        if path.name not in pages and path.read_text(encoding="utf-8").startswith(STAMP):
            changed.append(path.name)
            if not options.check:
                path.unlink()
    if changed and options.check:
        print("请重新生成手册，存在差异的页面为 " + "、".join(sorted(changed)))
        return 1
    print(f"函数手册共 {len(sources)} 个源模块，{len(pages)} 页。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
