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
OVERVIEW = {
    "基础": "数值运算、数组、字典、类型转换",
    "文本": "字符串截取与替换、正则表达式、编码转换",
    "文件": "读写、复制、移动、目录遍历",
    "时间": "日期计算、时间戳、定时器、计时",
    "数据处理": "JSON、配置项、环境变量",
    "网络": "HTTP 请求、响应、Cookie",
    "并发": "线程、进程、任务队列",
    "系统": "系统信息、控制台、运行命令",
    "excel": "读写 XLS 和 XLSX、工作表、单元格样式",
    "ffmpeg": "音视频转码、剪辑、合成",
    "seleniumUtil": "打开网页、定位元素、模拟输入",
    "wxefun": "已迁移至独立项目，查看兼容说明",
    "人工智能": "对话、图片生成、文字识别、图像分类",
    "图像处理": "图片读写、绘制、裁剪、颜色处理",
    "数据库": "SQLite、MySQL、Redis、MongoDB、Peewee",
    "模块": "二维码、图表、邮件、自动化、文件监控",
    "编码解码": "Base64、压缩、ZIP 归档",
    "编译器": "打包独立程序、管理进程与编译环境",
    "翻译": "多平台文本翻译、语音朗读",
    "补丁": "用 ujson 替换当前进程的 JSON 实现",
    "调试": "用 icecream 输出表达式和结果",
    "阿里云SDK": "对象存储 OSS、函数计算 FC",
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


def anchor(title: str) -> str:
    """分册用标识符、空格、点号和括号构成标题，GitHub 和 MkDocs 均保留中文。"""
    return re.sub(r"[^\w -]", "", title).lower().replace(" ", "-")


def brief(doc: str) -> str:
    """表格只展示简短首句，完整用法保留在分册中。"""
    first = doc.partition("\n")[0].partition("。")[0]
    if len(first) > 48:
        first = first.split("，", 1)[0]
        if len(first) > 48:
            first = "，".join(part.strip() for part in first.split(",", 2)[:2])
    return first.replace("|", "&#124;") or "详见分册"


def member_kind(fn: Function) -> str:
    """从装饰器识别属性和方法，在索引和分册中使用相同的名称。"""
    labels = {
        "property": "读属性",
        "setter": "写属性",
        "deleter": "删除属性",
        "classmethod": "类方法",
        "staticmethod": "静态方法",
    }
    for decorator in reversed(fn.decorator_list):
        name = ast.unparse(decorator).split(".")[-1]
        if name in labels:
            return labels[name]
    return ""


def module_entries(group: str, module: Module, seen: set[str]) -> tuple[list[str], list[str]]:
    """从同一条声明生成分册正文和索引行，防止同名方法链接到其他模块。"""
    details, rows = [], []
    for obj in module.declarations():
        members = methods(obj) if isinstance(obj, ast.ClassDef) else []
        writable = {fn.name for fn in members if member_kind(fn) == "写属性"}
        for node in (obj, *members):
            owner = f"{obj.name}." if node is not obj else ""
            name = owner + node.name
            if isinstance(node, ast.ClassDef):
                title, kind = f"类 {name}", "类"
            else:
                label = member_kind(node)
                title = f"{name}（{label}）" if label else name
                kind = label or ("方法" if owner else "函数")

            if anchor(title) in seen:
                title += f"（{module.name.rsplit('.', 1)[-1]}）"
            target = anchor(title)
            seen.add(target)
            details.append(("#### " if owner else "### ") + title)
            if not isinstance(node, ast.ClassDef):
                details.append(f"`{signature(node)}`")
            doc = documentation(node)
            if doc:
                details.append(doc)
            elif node.name != "__init__":
                details.append("此声明尚无独立文档字符串。")

            # 构造方法和属性写入保留在分册，属性只在总索引里列一次。
            if node.name.startswith("_") or kind in {"写属性", "删除属性"}:
                continue
            if kind == "读属性":
                kind = "读写属性" if node.name in writable else "只读属性"
            rows.append(f"| [{name}]({group}.md#{target}) | {kind} | {brief(doc)} |")
    return details, rows


def chapter(group: str, items: list[Module]) -> tuple[str, str]:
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
    seen = {anchor(LABELS.get(group, group)), *(anchor(module.name) for module in items)}
    tables, imports = [], []
    for module in items:
        lines.append(f"## {module.name}")
        doc = documentation(module.tree)
        if doc:
            lines.append(doc)
        details, rows = module_entries(group, module, seen)
        if not details:
            exported = module.exports()
            if exported:
                extra = [name for name in exported if name not in defined]
                summary = f"此入口显式导出 {len(exported)} 个名称。"
                if extra:
                    summary += "其他导出项包括 " + "、".join(f"`{x}`" for x in extra) + "。"
                lines.append(summary)
            else:
                lines.append("此模块没有直接声明公开函数或类，动态导入与第三方接口不在此展开。")
        lines.extend(details)
        if rows:
            tables.append(f"#### `{module.name}`")
            tables.append("\n".join(["| 名称 | 类型 | 用途 |", "| --- | --- | --- |", *rows]))
        elif not module.package:
            imports.append(
                f"| [`{module.name}`]({group}.md#{anchor(module.name)}) | {brief(doc)} |"
            )
    if imports:
        tables.append("\n".join(["| 模块入口 | 导入说明 |", "| --- | --- |", *imports]))
    return "\n\n".join(lines) + "\n", "\n\n".join(tables)


def index(sources: dict[str, Module], sections: dict[str, str]) -> str:
    """按用途导航，点分类定位到速查表，点接口名称直接查看签名和说明。"""
    lines = [
        STAMP,
        "# 函数总索引",
        "点击分类跳到本页速查表，点击接口名称查看参数和用法。也可以用 Ctrl+F 或 ⌘F 搜索函数名。",
    ]
    extensions = sorted(set(sections) - set(DOMAINS))
    for title, names in (("核心领域", DOMAINS), ("扩展和兼容模块", extensions)):
        lines.append(f"## {title}")
        if title == "扩展和兼容模块":
            lines.append(
                "部分扩展需要另装依赖或系统工具，详见[安装方法和支持范围](../使用教程/扩展.md)。"
            )
        table = ["| 分类 | 常用功能 | 分册与包入口 |", "| --- | --- | --- |"]
        for group in names:
            label = LABELS.get(group, group)
            package = sources.get(f"pyefun.{group}")
            intro = OVERVIEW.get(group) or (brief(documentation(package.tree)) if package else "")
            target = f"#{anchor(label)}" if sections[group] else f"{group}.md"
            table.append(f"| [{label}]({target}) | {intro} | [`pyefun.{group}`]({group}.md) |")
        lines.append("\n".join(table))
    lines.extend(
        [
            "## 按名称查找",
            "每张表对应一个实现模块。方法和属性按 `类名.成员名` 列出，点击属性名可查看读写用法。",
            '```python\nfrom pyefun.文本 import 取文本中间\n\nassert 取文本中间("123abc123", 3, 3) == "abc"\n```',
        ]
    )
    for group in [*DOMAINS, *extensions]:
        if sections[group]:
            lines.extend(
                [
                    f"### {LABELS.get(group, group)}",
                    f"[打开分册]({group}.md) · [返回分类](#函数总索引)",
                    sections[group],
                ]
            )

    lines.extend(
        [
            "## 维护说明",
            "旧版的 `pyefun.核心支持库` 和 `pyefun.核心易函数支持库` 导入路径仍可用。"
            "新代码可按页首分类从对应子包导入，也可使用 `import pyefun as ef`。",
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
    pages, sections = {}, {}
    for name, items in groups.items():
        pages[f"{name}.md"], sections[name] = chapter(name, items)
    pages[INDEX] = index(sources, sections)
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
