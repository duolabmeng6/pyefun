"""Linux 实编验收。装好 wheel 和打包工具后单独运行 python -I -m pytest tests/集成/check_编译.py。"""

import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import pytest

import pyefun
from pyefun.编译器 import 编译_nuitka, 编译_pyinstaller

程序 = """\
import sys
from typing import get_type_hints
import pyefun as ef
from pyefun import *

导入数 = sum(globals()[名称] is getattr(ef, 名称) for 名称 in ef.__all__)
assert get_type_hints(ehttp响应类.cookies.fget)["return"].__name__ == "CookieJar"
月末 = 日期时间("2024-01-31").增减日期时间(months=1).取日期()
print(ef.__version__, 月末, 到整数(sys.argv[1]), sys.argv[2])
print(导入数, 取文本左边("甲乙", 1), 文本_取左边("甲乙", "乙"))
"""


@pytest.mark.integration
@pytest.mark.skipif(sys.platform != "linux", reason="按 Linux 独立程序的目录和文件名验收")
@pytest.mark.parametrize("工具", ["PyInstaller", "Nuitka"])
def test_编译并独立运行中文接口(工具: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("PYTHONPATH", raising=False)
    项目 = tmp_path / "中文 项目"
    项目.mkdir()
    脚本 = 项目 / "receipt.py"
    脚本.write_text(程序, encoding="utf-8")
    if 工具 == "PyInstaller":
        assert 编译_pyinstaller(脚本) is not False
        产物 = 项目 / "dist/receipt"
    else:
        输出 = 项目 / "output"
        assert 编译_nuitka(脚本, 输出, "") is None
        产物 = 输出 / "receipt.dist/receipt.bin"

    脚本.unlink()
    空目录 = tmp_path / "运行"
    空目录.mkdir()
    结果 = subprocess.run(
        [产物, "9007199254740993", "青禾 书店"],
        cwd=空目录,
        capture_output=True,
        encoding="utf-8",
        timeout=30,
    )
    assert 结果.returncode == 0, 结果.stderr
    assert 结果.stdout == (
        f"{version('pyefun')} 2024-02-29 9007199254740993 青禾 书店\n{len(pyefun.__all__)} 甲 甲\n"
    )
