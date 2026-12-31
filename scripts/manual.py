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
from textwrap import dedent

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
    "文件存储": "本地、OSS、S3、七牛、只读访问、多盘管理和 efcFile 英文接口",
    "时间": "日期计算、时间戳、定时器、计时",
    "数据处理": "JSON、配置项、环境变量",
    "网络": "HTTP 请求、响应、Cookie",
    "并发": "线程、进程、任务队列",
    "系统": "系统信息、控制台、运行命令",
    "excel": "读写 XLS 和 XLSX、工作表、单元格样式",
    "ffmpeg": "音视频转码、截图、缩放、剪辑和合成",
    "seleniumUtil": "打开网页、定位元素、模拟输入",
    "wxefun": "已迁移至独立项目，查看兼容说明",
    "人工智能": "离线语音识别、字幕、语音合成、对话、图片生成、文字识别、图像分类",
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
PREREQUISITES = {
    "文件存储": "本地存储只需基础包，OSS 选装 `pyefun[cloud]`，S3 选装 `pyefun[s3]`，七牛选装 `pyefun[qiniu]`。各盘均支持[统一的中文和英文操作](../使用教程/文件存储.md)。",
    "数据处理": "JSON、INI 和进程环境变量可直接使用。解析或加载 `.env` 文本需要 `pyefun[config]` 中的 python-dotenv。",
    "时间": "日期计算、区间迭代和中英文格式化随基础包提供，无需安装 Pendulum。"
    "已安装 Pendulum 3 时自动沿用其对象。详见[兼容选项](../使用教程/快速开始.md#继续使用-pendulum)。",
    "文本": "已知来源编码时可直接转码。`pyefun[text]` 提供拼音转换所需的 pypinyin 和编码检测所需的 chardet。",
    "excel": "建议安装 `pyefun[excel]`。XLS 和 XLSX 的行列编号分别从 0 和 1 开始。缺少 Pillow 时，另存工作簿可能丢失原图。",
    "ffmpeg": "转码优先调用系统 `ffmpeg`，缺少时可安装 `pyefun[video]`。查询信息和两种自动合成接口另需系统 `ffprobe`。",
    "seleniumUtil": "只操作浏览器可[单装 Selenium](../使用教程/扩展.md#按用途安装)。本地需要浏览器和匹配的驱动，远程需要 WebDriver 服务。",
    "人工智能": "离线语音识别用 `pyefun[asr]` 和本地模型，已有时间轴生成字幕只需基础包。语音合成用 `pyefun[tts]`，对话、图片生成和 Markdown 排版用 `pyefun[ai]`，文字识别用 `pyefun[ocr]`，分类用 `pyefun[onnx]`。钉钉文字机器人还需要 `pyefun[mail]`。远程调用可能产生费用。",
    "数据库": "SQLite 可直接使用。MySQL、Redis、MongoDB 和 Peewee 分别对应 `mysql`、`redis`、`mongo` 和 `orm` 选装组。",
    "图像处理": "仅缩放或用 `图像操作PIL类` 处理图片时，可[单装 Pillow](../使用教程/扩展.md#按用途安装)。"
    "`图像操作类` 还需要 NumPy 和 OpenCV，可安装 `pyefun[image]`。中文绘字需要中文字体。",
    "翻译": "需要服务商 SDK 或朗读引擎时，可安装 `pyefun[translate]`。调用翻译会把原文发送给外部服务。",
    "阿里云SDK": "安装 `pyefun[cloud]` 后再导入客户端。访问云资源需要相应的授权，操作可能产生费用。",
    "补丁": "安装 `pyefun[devtools]` 后可用。启用补丁会改变当前进程的 JSON 行为。",
    "编译器": "进程管理可安装 `pyefun[devtools]`，打包程序和编译工具需要另行准备。",
    "模块": "按下表选择子模块导入。普通下载、QQ 邮件和 asyncio 协程池随基础包提供。桌面操作需要可交互的图形环境。",
    "调试": "安装 `pyefun[devtools]` 中的 icecream 后，`ic` 才会输出调试信息。",
}

# 包入口还导出少量常量、实例和别名。名称取自 __all__，这里补充无法从函数签名推断的用法。
EXPORT_NOTES = {
    "文件存储": {"FileStorageInterface": ("类别名", "`文件存储接口` 的英文名称，可实现自定义存储")},
    "人工智能": {"音频转字幕": ("函数别名", "与 `语音转字幕` 相同，用本地模型生成 SRT 或 WebVTT")},
    "系统": {
        "异常显示信息": ("整数", "当前异常提示级别，修改后通过 `pyefun.异常显示信息` 读取最新值"),
        "参考_enter": ("文本", "上下文管理器入口方法的参考链接"),
        "报错_列表索引": ("文本", "列表索引越界提示"),
        "报错_层级": ("文本", "调用层级的提示标题"),
        "报错_按索引取项": ("文本", "对象不支持按索引取项的提示"),
        "报错_无属性": ("文本", "对象没有指定属性的提示"),
        "报错_递归": ("文本", "递归层数过深的提示"),
        "报错_除零": ("文本", "除数为零的提示"),
    },
    "数据库": {"SQLite数据库": ("类别名", "`sqlite工具类` 的别名，随基础包提供")},
    "调试": {"ic": ("可调用对象", "输出表达式和结果，缺少 icecream 时仅返回参数")},
    "编译器": {
        "pid": ("整数或 None", "当前受管子进程号，任务结束后恢复为 None"),
        "上一次依赖": ("文本", "最近一次补齐依赖时成功复制的源路径，初始为空串"),
        "日志": ("实例", "共享的日志类对象，可设置编译日志回调"),
        "编译器配置": ("实例", "共享的编译器配置类对象，提供默认编译器路径"),
    },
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
    owners = {"pyefun.efcFile": "文件存储"}
    for name in DOMAINS:
        for node in ast.walk(sources[f"pyefun.{name}"].tree):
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


def paragraph(text: str) -> str:
    """中文在句中换行时直接接续，英文单词间保留空格。"""
    return re.sub(r"(?<=[\u4e00-\u9fff])\n\s*(?=[\u4e00-\u9fff])", "", text).replace("\n", " ")


def fields(block: str) -> dict[str, str]:
    """读取 Args 或 Raises 中的条目，将缩进续行保留在上一条说明里。"""
    result = {}
    name = ""
    for line in block.splitlines():
        key, sep, text = line.partition(":")
        key = key.lstrip("*")
        if sep and all(part.isidentifier() for part in key.split(".")):
            if key in result:
                raise ValueError(f"重复说明 {key}，请合并成一项")
            name = key
            result[name] = text.strip()
        elif line.strip() and name and line[:1].isspace():
            result[name] += "\n" + line.strip()
        elif line.strip():
            raise ValueError("请用“名称: 说明”逐项填写 Args 或 Raises，续行需要缩进")
    return {key: paragraph(value) for key, value in result.items()}


@dataclass
class Doc:
    text: str
    params: dict[str, str]
    returns: str
    errors: dict[str, str]
    examples: str


def documentation(node: ast.Module | Declaration) -> Doc:
    """按 Google 风格拆分说明、参数、返回结果、异常和示例，不执行文档内容。"""
    raw = ast.get_docstring(node) or ""
    if SENSITIVE.search(raw):
        raise ValueError(f"发现疑似凭据，请检查 {getattr(node, 'name', '模块')} 的文档字符串")
    parts = re.split(r"(?m)^(Args|Returns|Raises|Examples):[ \t]*\n", raw)
    sections = {}
    for key, value in zip(parts[1::2], parts[2::2]):
        if key in sections:
            raise ValueError(f"重复的 {key} 段，请合并")
        sections[key] = dedent(value).strip()
    return Doc(
        html.escape(parts[0].strip(), quote=False),
        fields(sections.get("Args", "")),
        paragraph(sections.get("Returns", "")),
        fields(sections.get("Raises", "")),
        sections.get("Examples", ""),
    )


def cell(text: str) -> str:
    """文本中的竖线不能拆开表格。"""
    return html.escape(text, quote=False).replace("|", "&#124;").replace("\n", " ")


# 泛型描述输入输出的关系。内置时刻和 Pendulum 的 DateTime 都是 datetime.datetime 的子类。
TYPE_LABELS = {
    "pyefun.核心支持库.数组操作": {"_T": "元素类型"},
    "pyefun.核心支持库.时钟": {"_回调": "回调函数类型"},
    "pyefun.核心支持库.公用函数": {"_参数": "参数列表", "_返回": "原返回类型"},
    "pyefun.翻译.朗读模块": {"_P": "参数列表"},
    "pyefun.翻译.翻译工厂类": {"_翻译接口": "翻译对象"},
    "pyefun.核心易函数支持库.网络请求": {"_网络类型": "http.cookiejar"},
    "pyefun.核心支持库.日期时间操作": {
        "_datetime": "datetime.datetime",
        "DateTime": "datetime.datetime",
        "Interval": "Iterable",
    },
}


class TypeNames(ast.NodeTransformer):
    """只替换注解里的名称，不要求读者导入实现文件的私有类型。"""

    def __init__(self, module: Module):
        names = TYPE_LABELS.get(module.name, {})
        self.aliases = {name: ast.parse(text, mode="eval").body for name, text in names.items()}
        for node in module.tree.body:
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            target = node.targets[0]
            if (
                isinstance(target, ast.Name)
                and target.id.startswith("_")
                and self.is_union(node.value)
            ):
                self.aliases[target.id] = node.value

    @staticmethod
    def is_union(value: ast.expr) -> bool:
        """仅展开形如 str | os.PathLike[str] 的静态类型，跳过调用和配置值。"""
        if not isinstance(value, ast.BinOp) or not isinstance(value.op, ast.BitOr):
            return False
        allowed = (
            ast.Name,
            ast.Load,
            ast.Subscript,
            ast.Attribute,
            ast.Tuple,
            ast.List,
            ast.BinOp,
            ast.BitOr,
        )
        return all(
            isinstance(node, allowed)
            or isinstance(node, ast.Constant)
            and (node.value is None or node.value is Ellipsis or isinstance(node.value, bool))
            for node in ast.walk(value)
        )

    def visit_Name(self, node: ast.Name) -> ast.expr:
        return self.aliases.get(node.id, node)

    def render(self, node: ast.expr | None) -> str:
        return annotation(self.visit(deepcopy(node)) if node is not None else None)


def annotation(node: ast.expr | None) -> str:
    """联合类型用中文分隔，容器内部的竖线用 HTML 实体保护。"""
    if node is None:
        return "未标注"
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return f"{annotation(node.left)} 或 {annotation(node.right)}"
    text = ast.unparse(node)
    if "|" in text or "`" in text:
        return f"<code>{cell(text)}</code>"
    return f"`{text}`"


# 除空串外，仅展示常用的公开格式、语言和标点，其他文本可能是业务配置。
SAFE_TEXT_DEFAULTS = {
    "utf-8",
    "utf8",
    "auto",
    "zh",
    "zh-CHS",
    "GET",
    "sha1",
    "now",
    ".",
    ",",
    "\r\n",
    "w",
    "left",
    "none",
    "plain",
    "info",
    "Node",
    "chromedriver",
    "宋体",
    "微软雅黑",
    "A1",
    "A1:A10",
    "ffffff",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%i:%S",
    "YYYY-MM-DD HH:mm:ss",
    "提示",
    "确定",
    "D",
    "cache",
    ".pkl",
}


def numeric(node: ast.expr) -> bool:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        node = node.operand
    return isinstance(node, ast.Constant) and isinstance(node.value, (int, float))


def requirement(arg: ast.arg, default: ast.expr | None) -> str:
    """只列出常用字面量，不求值函数调用，不抄录账号和密钥。"""
    if default is None:
        return "必填"
    if isinstance(default, ast.Constant):
        if default.value == "":
            return '默认 `""`'
        if default.value is None or isinstance(default.value, bool):
            return f"默认 `{default.value}`"
    if re.search(r"密码|密钥|令牌|口令|账号|token|secret|password|api_key|cookie", arg.arg, re.I):
        return "可省略"
    if (
        numeric(default)
        or (isinstance(default, ast.Tuple) and all(map(numeric, default.elts)))
        or (isinstance(default, ast.Constant) and default.value in SAFE_TEXT_DEFAULTS)
    ):
        return f"默认 `{ast.unparse(default)}`"
    return "可省略"


def parameter_table(
    fn: Function, owner: str, descriptions: dict[str, str], types: TypeNames
) -> str:
    """匹配位置和关键字参数的各自默认值，隐藏绑定方法的隐式接收者。"""
    args = fn.args
    positional = args.posonlyargs + args.args
    defaults = [None] * (len(positional) - len(args.defaults)) + args.defaults
    rows: list[list[str]] = []
    remaining = descriptions.copy()
    missing = []

    def add(arg: ast.arg, rule: str, prefix: str = "") -> None:
        description = remaining.pop(arg.arg, "")
        if not description.strip():
            missing.append(arg.arg)
        rows.append([f"`{prefix}{arg.arg}`", types.render(arg.annotation), rule, cell(description)])

    for index, (arg, default) in enumerate(zip(positional, defaults)):
        if owner and index == 0 and arg.arg in {"self", "cls"} and member_kind(fn) != "静态方法":
            continue
        mode = "仅限位置，" if arg in args.posonlyargs else ""
        add(arg, mode + requirement(arg, default))
    if args.vararg:
        add(args.vararg, "任意个位置参数", "*")
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        add(arg, "仅限关键字，" + requirement(arg, default))
    if args.kwarg:
        add(args.kwarg, "任意个关键字参数", "**")

    if missing or remaining:
        issues = []
        if missing:
            issues.append("请在 Args 补充参数说明 " + "、".join(missing))
        if remaining:
            issues.append("请更正 Args 中不存在的参数 " + "、".join(remaining))
        raise ValueError("。".join(issues))
    return table(["参数", "类型", "传入要求", "说明"], rows) if rows else ""


def result_type(node: Function, types: TypeNames) -> str:
    """有些兼容装饰器会改变调用方实际拿到的结果。"""
    decorators = {ast.unparse(d) for d in node.decorator_list}
    if "threaded" in decorators:
        return "`Thread`"
    result = types.render(node.returns)
    alternatives = result.split(" 或 ")
    if "异常处理返回类型逻辑型" in decorators and not {"`Literal[False]`", "`bool`"}.intersection(
        alternatives
    ):
        result += " 或 `False`"
    return result


def table(headers: list[str], rows: list[list[str]]) -> str:
    return "\n".join(
        "| " + " | ".join(row) + " |" for row in [headers, ["---"] * len(headers), *rows]
    )


def details_for(
    node: Declaration, owner: str, doc: Doc, init_params: dict[str, str], types: TypeNames
) -> list[str]:
    """先说用途，仅展示当前接口实际需要的参数、结果、异常和示例。"""
    parts = [doc.text] if doc.text else []
    if not isinstance(node, ast.ClassDef):
        if node.name == "__init__":
            if not parts:
                parts.append(f"创建 `{owner.removesuffix('.')}` 实例。")
            if repeated := init_params.keys() & doc.params.keys():
                raise ValueError("类和构造方法重复说明了参数 " + "、".join(sorted(repeated)))
            params = init_params | doc.params
        else:
            params = doc.params
        if isinstance(node, ast.AsyncFunctionDef):
            parts.append("这是异步方法，调用时使用 `await`。")
        if params_md := parameter_table(node, owner, params, types):
            parts.append(params_md)
        if node.name != "__init__":
            label = "属性类型" if member_kind(node) == "读属性" else "返回值"
            result = f"**{label}**　{result_type(node, types)}"
            if doc.returns:
                result += "　" + html.escape(doc.returns, quote=False)
            parts.append(result)
    if doc.errors:
        parts.append(
            table(
                ["异常", "触发条件"], [[f"`{key}`", cell(text)] for key, text in doc.errors.items()]
            )
        )
    if doc.examples:
        language = "pycon" if doc.examples.startswith(">>>") else "python"
        parts.extend(["**示例**", f"```{language}\n{doc.examples}\n```"])
    return parts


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


def module_entries(
    group: str, module: Module, seen: set[str]
) -> tuple[list[str], list[str], list[str]]:
    """从同一条声明生成分册正文和索引行，防止同名方法链接到其他模块。"""
    details, rows, examples = [], [], []
    types = TypeNames(module)
    for obj in module.declarations():
        members = methods(obj) if isinstance(obj, ast.ClassDef) else []
        writable = {fn.name for fn in members if member_kind(fn) == "写属性"}
        init_params = {}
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
            try:
                doc = documentation(node)
                if isinstance(node, ast.ClassDef):
                    init_params = doc.params
                details.extend(details_for(node, owner, doc, init_params, types))
            except ValueError as error:
                raise ValueError(f"{module.name}.{name} 第 {node.lineno} 行。{error}") from error
            if doc.examples:
                examples.append(f"[{name}](#{target})")

            # 构造方法和属性写入保留在分册，属性只在总索引里列一次。
            if node.name.startswith("_") or kind in {"写属性", "删除属性"}:
                continue
            if kind == "读属性":
                kind = "读写属性" if node.name in writable else "只读属性"
            rows.append(f"| [{name}]({group}.md#{target}) | {kind} | {brief(doc.text)} |")
    return details, rows, examples


def chapter(group: str, items: list[Module]) -> tuple[str, str]:
    """每个领域或扩展生成一卷，保留实现路径、函数、类、方法和文档字符串。"""
    label = LABELS.get(group, group)
    navigation = "[返回函数总索引](函数总索引.md)"
    if any(not module.package or module.declarations() for module in items):
        navigation += f" · [按名称速查](函数总索引.md#{anchor(label)})"
    header = [STAMP, f"# {label}", navigation]
    if group in PREREQUISITES:
        header.append(PREREQUISITES[group] + "[安装方法和验证范围](../使用教程/扩展.md)")
    directory, lines = [], []
    defined = {obj.name for module in items for obj in module.declarations()}
    seen = {anchor(label), *(anchor(module.name) for module in items)}
    tables, imports = [], []
    for module in items:
        doc = documentation(module.tree)
        details, rows, examples = module_entries(group, module, seen)
        name = module.name.removeprefix("pyefun.")
        if name.startswith((*CORE, group + ".")):
            name = name.split(".", 1)[-1]
        info = brief(doc.text)
        if module.name == f"pyefun.{group}":
            name = "包入口"
            info = OVERVIEW.get(group, info)
        directory.append([f"[{name}](#{anchor(module.name)})", info, "<br>".join(examples)])
        lines.append(f"## {module.name}")
        if doc.text:
            lines.append(doc.text)
        if not details:
            exported = module.exports()
            if exported:
                extra = [name for name in exported if name not in defined]
                summary = f"此入口显式导出 {len(exported)} 个名称。"
                if extra and module.name != f"pyefun.{group}":
                    summary += "其他导出项包括 " + "、".join(f"`{x}`" for x in extra) + "。"
                lines.append(summary)
                if extra and module.name == f"pyefun.{group}":
                    export_rows = []
                    notes = EXPORT_NOTES.get(group, {})
                    target = f"{group}.md#{anchor(module.name)}"
                    for item in extra:
                        if item not in notes:
                            raise ValueError(f"请在 EXPORT_NOTES 补充 {module.name}.{item} 的说明")
                        kind, note = notes[item]
                        export_rows.append([f"`{item}`", kind, note])
                        rows.append(f"| [{item}]({target}) | {kind} | {note} |")
                    lines.append(table(["包入口名称", "类型", "用途"], export_rows))
            else:
                lines.append("此模块没有直接声明公开函数或类，动态导入与第三方接口不在此展开。")
        lines.extend(details)
        if rows:
            tables.append(f"#### `{module.name}`")
            tables.append("\n".join(["| 名称 | 类型 | 用途 |", "| --- | --- | --- |", *rows]))
        elif not module.package:
            imports.append(
                f"| [`{module.name}`]({group}.md#{anchor(module.name)}) | {brief(doc.text)} |"
            )
    if imports:
        tables.append("\n".join(["| 模块入口 | 导入说明 |", "| --- | --- |", *imports]))
    if any(row[2] for row in directory):
        header.append(table(["模块", "主要用途", "示例入口"], directory))
    else:
        header.append(table(["模块", "主要用途"], [row[:2] for row in directory]))
    return "\n\n".join(header + lines) + "\n", "\n\n".join(tables)


def index(sources: dict[str, Module], sections: dict[str, str]) -> str:
    """按用途导航，点分类定位到速查表，点接口名称直接查看参数和用法。"""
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
                "扩展按子模块导入。表中包名链接到分册，具体导入路径见各组速查表上方的模块名。"
                "部分扩展需要另装依赖或系统工具，详见[安装方法和支持范围](../使用教程/扩展.md)。"
            )
        else:
            lines.append(
                "八个领域包的公开名称也能从 `pyefun` 根包导入，支持 `from pyefun import *`。"
                "同名的旧接口请按[导入示例](#按名称查找)区分。"
            )
        categories = []
        for group in names:
            label = LABELS.get(group, group)
            package = sources.get(f"pyefun.{group}")
            intro = OVERVIEW.get(group) or (
                brief(documentation(package.tree).text) if package else ""
            )
            target = f"#{anchor(label)}" if sections[group] else f"{group}.md"
            categories.append([f"[{label}]({target})", intro, f"[`pyefun.{group}`]({group}.md)"])
        lines.append(table(["分类", "常用功能", "分册与包入口"], categories))
    lines.extend(
        [
            "## 按名称查找",
            "方法和属性按 `类名.成员名` 列出。先导入类，再通过实例调用方法或读写属性。",
            table(
                ["要用的接口", "导入示例"],
                [
                    [
                        "[紧凑 JSON](数据处理.md#json到文本)，与根包相同",
                        "`from pyefun.数据处理 import json到文本`",
                    ],
                    [
                        "[旧版 JSON](基础.md#json到文本)，保留标准库格式",
                        "`from pyefun.核心支持库.类型转换 import json到文本`",
                    ],
                    [
                        "[SQLite 数据库](数据库.md#类-sqlite工具类)",
                        "`from pyefun.数据库 import SQLite数据库`",
                    ],
                    [
                        "[带进度回调的下载](模块.md#下载文件)",
                        "`from pyefun.模块.文件下载 import 下载文件`",
                    ],
                ],
            ),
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
            "核心接口可用 `import pyefun as ef`。扩展接口请查对应分册的包入口和子模块。",
            f"此索引扫描了 {len(sources)} 个 Python 模块和包入口。通过 AST 读取非测试文件中的顶层公开定义，"
            "另列出包入口显式导出的别名、常量和实例。生成时不加载扩展、不执行示例，也不展开继承成员或外部库。"
            "分册列出常用默认值，其他选填参数标为“可省略”。调用实例方法时无需传入 `self`。",
            "按[维护手册](../开发规范/维护手册.md)更新源码中的文档字符串，在仓库根目录生成并核对手册。"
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
        try:
            pages[f"{name}.md"], sections[name] = chapter(name, items)
        except ValueError as error:
            parser.error(str(error))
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
