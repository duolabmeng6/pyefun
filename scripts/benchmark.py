"""对照固定的候选版提交与当前源码。仅使用本地 Git 对象和临时目录。"""

from __future__ import annotations

import importlib
import io
import platform
import statistics
import subprocess
import sys
import timeit
import zipfile
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
BASE = "156d34926183720e8ad10d001ede3ab93d188afa"


def load(root: Path) -> tuple[ModuleType, type]:
    """分别加载两份完整的包，保留已绑定的函数和全局变量。"""
    for name in list(sys.modules):
        if name == "pyefun" or name.startswith("pyefun."):
            del sys.modules[name]
    sys.path.insert(0, str(root))
    try:
        module = importlib.import_module("pyefun")
        assert Path(module.__file__ or "").resolve().parent == root / "pyefun"
        return module, importlib.import_module("pyefun.excel.excel_openpyxl2").表格
    finally:
        sys.path.pop(0)


def cases(root: Path):
    log = "INFO sample=12345 path=/status result=accepted " * 40
    sparse = "".join(
        f"2026-12-19 10:21:09 INFO payment_id={i:010d} status=success requester="
        + ("service@company.test" if i % 1000 == 500 else "system")
        + "\n"
        for i in range(25000)
    )
    yield "取最小数", "百万项 range", (range(1_000_000),)
    yield "取最大数", "百万项倒序 range", (range(1_000_000, -1_000_000, -2),)
    yield "取最小数", "四项列表", ([1, 2, 3, 4],)
    yield "日期到时间戳", "整数秒", (1704164645,)
    yield "日期到时间戳", "无时区字符串", ("2024-01-02 03:04:05",)
    yield "日期到时间戳", "带时区字符串", ("2024-01-02T03:04:05+08:00",)
    yield "取文本长度", "ASCII 日志", (log,)
    yield "文本_取邮箱号码", "无匹配", (log,)
    yield "文本_取邮箱号码", "25000 行含 25 地址", (sparse,)
    yield "文本_取邮箱号码", "连续 1000 地址", ("a@b.cc " * 1000,)
    yield "文本_取网址", "无匹配", (log,)
    yield "文本_取网址", "中文含网址", ("中文日志 " * 300 + "https://example.org",)
    yield "到半角", "64 KiB ASCII", ("a" * 65536,)
    yield "正则匹配数字", "六位", ("210000",)
    yield "到整数", "小数文本", ("123.456",)
    yield "取整数", "小数文本", ("123.456",)
    yield "json到文本", "中文字段", ({"内容": "甲乙" * 8192},)
    yield "提示", "含 500 个引号字段", ("TypeError", str([f"field_{i:04d}" for i in range(500)]))
    for i in range(20):
        directory = root / str(i)
        directory.mkdir()
        for j in range(200):
            (directory / f"{j}.{'txt' if j % 10 else 'jpg'}").touch()
    yield "文件_枚举", "4000 项命中 400", (root, ".jpg")
    yield "目录_枚举", "4000 项", (root,)
    yield "延时", "5 毫秒", (0.005,)
    network = "".join(
        f"2026-12-19 12:00:00 INFO order={i:010d} endpoint="
        + ("192.0.2.10:8080" if i % 1000 == 500 else "local")
        + "\n"
        for i in range(25000)
    )
    for name in ("文本_取IP地址", "文本_取IP跟端口"):
        yield name, "25000 行含 25 地址", (network,)
        yield name, "连续 1000 地址", ("192.0.2.10:8080 " * 1000,)
        yield name, "含小数无匹配", ("duration=0.27 " * 1000,)
    yield "正则匹配IP地址", "合法地址", ("192.0.2.10",)
    yield "正则匹配IP地址", "前导零", ("192.0.02.10",)
    yield "文本_取手机号码", "短文本", ("tel 13900000000",)
    yield "文本_取手机号码", "数字密集日志", (network,)
    yield "文本_取网址", "带时间戳无网址", (network,)
    yield (
        "文本_取网址",
        "25000 行含 25 网址",
        (network.replace("192.0.2.10:8080", "https://example.org"),),
    )
    yield "文本_取网址", "连续 1000 网址", ("https://example.org " * 1000,)
    chinese = "订单已提交，正在配送。订单号 20260123。\n" * 2048
    yield "编码_USC2到ANSI", "普通中文记录", (chinese,)
    yield "编码_USC2到ANSI", "含转义记录", (r"\u8ba2\u5355=20260123\n" * 2048,)
    yield "文本_TAB转空格", "无制表符", (log * 32,)
    yield "文本_TAB转空格", "制表符分列", ("甲\t10\t0.25\n" * 4000,)
    for command in ("文本区分_只取数字", "文本区分_只取字母"):
        yield command, "日志字段", (log * 32,)
        yield command, "短编号", ("AB-8072-R",)
        yield command, "中英文与非 ASCII 数字", ("第１２组 ID=31\n" * 200,)
    yield "文本_汉字转拼音", "英文文件名", ("monthly-reports_2026_12_19.xlsx",)
    yield "文本_汉字转拼音", "英文日志", (log * 16,)
    yield "文本_汉字转拼音", "中英文混合", ("上海 2026 年 12 月工作安排", "-")
    yield "文本_取出文本中汉字", "英文日志", (log * 16,)
    yield "文本_取双字节字符", "英文日志", (log * 16,)


def measure(fn, args):
    timer = timeit.Timer("fn(*args)", globals={"fn": fn, "args": args})
    number = 1
    while (elapsed := timer.timeit(number)) < 0.01:
        number *= min(100, max(2, int(0.015 / max(elapsed, 1e-9))))
    return lambda: timer.timeit(number) * 1e6 / number


def compare(name, label, args, before, after):
    previous, result = before(*args), after(*args)
    if type(previous) is not type(result) or previous != result:
        raise ValueError(f"{name} 的 {label} 结果不一致")
    timers = [measure(fn, args) for fn in (before, after)]
    samples: list[list[float]] = [[], []]
    for i in range(7):
        for j in (i % 2, 1 - i % 2):
            samples[j].append(timers[j]())
    a, b = map(statistics.median, samples)
    print(f"| {name} | {label} | {a:.4f} | {b:.4f} | {a / b:.2f}× |", flush=True)


def compare_excel(path: Path, old_table: type, new_table: type):
    """两份库分别打开同一个文件。仅测读取本列，建表与打开工作簿不计时。"""
    from openpyxl import Workbook

    book = Workbook()
    sheet = book.active
    assert sheet is not None
    for i in range(300):
        sheet.append([i, "商品", i % 17, 100 + i])
    book.save(path)
    book.close()
    for readonly, label in [(False, "普通"), (True, "只读")]:
        with ExitStack() as stack:
            old, new = old_table(), new_table()
            for table in (old, new):
                table.读取_工作簿对象(path, 只读=readonly)
                stack.callback(table.关闭)
            compare(
                "表格.取某列的所有内容",
                f"{label} 300 行",
                (3,),
                old.取某列的所有内容,
                new.取某列的所有内容,
            )


def main():
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", BASE, "pyefun", "pyproject.toml"], cwd=ROOT
    )
    with TemporaryDirectory() as checkout, TemporaryDirectory() as data:
        with zipfile.ZipFile(io.BytesIO(archive)) as files:
            files.extractall(checkout)
        (old, old_table), (new, new_table) = load(Path(checkout).resolve()), load(ROOT)
        assert old.__all__ == new.__all__
        print(
            platform.python_implementation(), platform.python_version(), platform.system(), BASE[:7]
        )
        print("| 命令 | 输入 | 基线 μs | 当前 μs | 基线 / 当前 |")
        print("| --- | --- | ---: | ---: | ---: |")
        for name, label, args in cases(Path(data)):
            before, after = getattr(old, name), getattr(new, name)
            compare(name, label, args, before, after)
        compare_excel(Path(data) / "订单.xlsx", old_table, new_table)


if __name__ == "__main__":
    main()
