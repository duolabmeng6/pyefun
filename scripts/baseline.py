"""从只读 Git 对象提取 1.x 声明。只保存名称和参数，不执行历史代码或导出配置值。"""

import ast
import json
import subprocess
from pathlib import Path

REV = "cde90fdc233c214e7c9b9421c9e9a207e0b89716"
TARGET = Path("docs/技术资料/旧版接口.json")


def snapshot() -> dict[str, dict[str, list[str]]]:
    """保留模块、类、方法以及函数参数次序，供逐版本比对。"""
    files = (
        subprocess.check_output(
            ["git", "ls-tree", "-r", "-z", "--name-only", REV, "pyefun"]
        )
        .decode()
        .split("\0")
    )
    result = {}
    for name in files:
        if not name.endswith(".py") or name.lower().endswith("_test.py"):
            continue
        source = subprocess.check_output(["git", "show", f"{REV}:{name}"])
        tree = ast.parse(source, filename=name)
        items = {}
        for item in tree.body:
            if isinstance(item, ast.ClassDef) and not item.name.startswith("_"):
                items[item.name] = []
                entries = [(item.name + ".", method) for method in item.body]
            else:
                entries = [("", item)]
            for prefix, node in entries:
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if node.name.startswith("_") and node.name != "__init__":
                    continue
                args = node.args
                items[prefix + node.name] = [
                    a.arg for a in args.posonlyargs + args.args + args.kwonlyargs
                ]
        result[name] = items
    return result


if __name__ == "__main__":
    data = snapshot()
    # 每个模块一行，便于差异比对。
    rows = [json.dumps({k: v}, ensure_ascii=False)[1:-1] for k, v in data.items()]
    TARGET.write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8")
    print(f"{len(data)} 个文件，{sum(map(len, data.values()))} 个声明（含构造方法）")
