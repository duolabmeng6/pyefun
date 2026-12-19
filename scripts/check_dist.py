"""检查当前目录 dist 中的两个发行物，再在独立虚拟环境中验证安装。"""

from __future__ import annotations

import os
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
VERSION = PROJECT["version"]


def check_files() -> Path:
    """避免旧版本、测试、运行状态或缺失模块进入用户安装包。"""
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
        modules = {p for p in paths if p.startswith("pyefun/")}
        assert modules == expected, modules ^ expected
        assert not any(p.lower().endswith("_test.py") for p in modules)
        info = package.read(f"pyefun-{VERSION}.dist-info/METADATA")
        metadata = BytesParser().parsebytes(info)
        assert metadata["Version"] == VERSION
        assert metadata["Requires-Python"] == PROJECT["requires-python"]
        assert set(metadata.get_all("Provides-Extra") or []) == set(
            PROJECT["optional-dependencies"]
        )
    with tarfile.open(source) as package:
        paths = {p.partition("/")[2] for p in package.getnames()}
        assert expected <= paths
        assert {"pyproject.toml", "LICENSE", "README.md", "tests/test_公开接口.py"} <= paths
        assert not any(p.endswith((".env", ".cookie", ".pyc")) for p in paths)
    return wheel


def check_install(wheel: Path) -> None:
    """从源码目录外用用户可见的依赖声明安装并执行真实调用。"""
    with tempfile.TemporaryDirectory() as directory:
        python = (
            Path(directory) / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        )
        subprocess.run(["uv", "venv", "--python", "3.11", "venv"], cwd=directory, check=True)
        subprocess.run(
            ["uv", "pip", "install", "--python", python, wheel], cwd=directory, check=True
        )
        subprocess.run(["uv", "pip", "check", "--python", python], cwd=directory, check=True)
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
    check_install(check_files())
