"""检查当前目录 dist 中的两个发行物，再在独立虚拟环境中验证安装。"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from collections.abc import Iterable
from email.parser import BytesParser
from pathlib import Path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
VERSION = PROJECT["version"]


def check_public_paths(paths: Iterable[str]) -> None:
    """只核对 Git 或发行物的文件名，不读取本地配置。"""
    for path in paths:
        name = Path(path).name.casefold()
        if name.endswith((".cookie", ".env")) or (
            name.startswith(".env.") and name != ".env.example"
        ):
            raise ValueError("发现本地配置或会话文件，请检查跟踪清单并移除相应文件")


def check_files() -> Path:
    """避免旧版本、测试、运行状态或缺失模块进入用户安装包。"""
    if (ROOT / ".git").exists():
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        check_public_paths(os.fsdecode(tracked).split("\0"))
    wheel = DIST / f"pyefun-{VERSION}-py3-none-any.whl"
    source = DIST / f"pyefun-{VERSION}.tar.gz"
    assert {p.name for p in DIST.iterdir() if p.is_file()} == {wheel.name, source.name}
    expected = {
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "pyefun").rglob("*")
        if p.is_file() and p.suffix in {".py", ".js", ".typed"}
    }
    assert "pyefun/py.typed" in expected and "pyefun/seleniumUtil/stealth.min.js" in expected
    with zipfile.ZipFile(wheel) as package:
        assert package.testzip() is None
        paths = set(package.namelist())
        check_public_paths(paths)
        modules = {p for p in paths if p.startswith("pyefun/")}
        assert modules == expected, modules ^ expected
        assert not any(p.lower().endswith("_test.py") for p in modules)
        for name in modules:
            assert package.read(name) == (ROOT / name).read_bytes(), name
        info = package.read(f"pyefun-{VERSION}.dist-info/METADATA")
        metadata = BytesParser().parsebytes(info)
        assert metadata["Version"] == VERSION
        assert metadata["Requires-Python"] == PROJECT["requires-python"]
        assert set(metadata.get_all("Provides-Extra") or []) == set(
            PROJECT["optional-dependencies"]
        )
        requirements = {Requirement(item) for item in PROJECT["dependencies"]}
        for group, dependencies in PROJECT["optional-dependencies"].items():
            for item in dependencies:
                joiner = " and " if ";" in item else "; "
                requirements.add(Requirement(f'{item}{joiner}extra == "{group}"'))
        declared = {Requirement(item) for item in metadata.get_all("Requires-Dist", [])}
        assert declared == requirements, declared ^ requirements
    with tarfile.open(source) as package:
        paths = {p.partition("/")[2] for p in package.getnames()}
        assert expected <= paths
        required = {
            "pyproject.toml",
            "LICENSE",
            "README.md",
            "tests/test_公开接口.py",
            "示例代码/test.png",
            "示例代码/pandas/stock_data.csv",
            "示例代码/pandas/stock_data.xlsx",
        }
        assert required <= paths, required - paths
        check_public_paths(paths)
        assert not any(p.endswith(".pyc") for p in paths)
    return wheel


def check_install(wheel: Path, group: str = "", pin: str = "") -> None:
    """从源码目录外用用户可见的依赖声明安装并执行真实调用。"""
    print("正在验证", group or "基础包", pin, flush=True)
    with tempfile.TemporaryDirectory() as directory:
        python = (
            Path(directory) / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        )
        subprocess.run(
            ["uv", "venv", "-q", "--python", sys.executable, "venv"], cwd=directory, check=True
        )
        target = f"pyefun[{group}] @ {wheel.as_uri()}" if group else str(wheel)
        packages = [target, pin] if pin else [target]
        subprocess.run(
            ["uv", "pip", "install", "-q", "--python", python, *packages], cwd=directory, check=True
        )
        subprocess.run(["uv", "pip", "check", "-q", "--python", python], cwd=directory, check=True)
        if group:
            script = ROOT / "tests" / "集成" / "check_选装.py"
            subprocess.run([python, "-I", script, group, VERSION], cwd=directory, check=True)
            return
        smoke = """
from importlib.util import find_spec
from pathlib import Path
import sys
import pyefun as ef
from pyefun import *
from pyefun.文件 import 写到文件
assert ef.__version__ == sys.argv[1]
assert Path(ef.__file__).is_relative_to(sys.prefix)
assert not any(find_spec(name) for name in ('selenium', 'cv2', 'PIL', 'dotenv', 'ujson', 'pendulum'))
assert 取文本中间("甲A乙", 1, 2) == "A乙"
assert 创建日期时间("2024-02-29").取日期() == "2024-02-29"
assert 日期时间(0).到文本() == "1970-01-01 08:00:00"
assert 日期时间("2024-01-31").增减日期时间(months=1).取日期() == "2024-02-29"
assert [d.day for d in 时间迭代("2024-02-28", "2024-03-01").range("days")] == [28, 29, 1]
assert 写到文件("验证.json", {"值": 3})
assert json加载(读入文本("验证.json")) == {"值": 3}
with eRequests() as client:
    assert client.req is not None
print(ef.__version__, "独立安装验证通过")
"""
        subprocess.run([python, "-I", "-c", smoke, VERSION], cwd=directory, check=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请禁用 Python 优化模式，以确保检查断言执行")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--extras", action="store_true", help="逐组隔离安装选装依赖，另测 OpenAI 下限"
    )
    args = parser.parse_args()
    wheel = check_files()
    check_install(wheel)
    if args.extras:
        for group in PROJECT["optional-dependencies"]:
            check_install(wheel, group)
        ai = map(Requirement, PROJECT["optional-dependencies"]["ai"])
        sdk = next(item for item in ai if item.name == "openai")
        minimum = next(spec.version for spec in sdk.specifier if spec.operator == ">=")
        check_install(wheel, "ai", f"openai=={minimum}")
