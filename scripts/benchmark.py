"""对照指定提交与当前源码。仅使用本地 Git 对象和临时目录。"""

from __future__ import annotations

import argparse
import importlib
import io
import json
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


def core_cases(ef: ModuleType):
    """每项处理同一批 1000 条合成订单。输入准备和比较结果均不计时。"""
    from urllib.parse import quote

    dates = [f"2026-12-{i % 28 + 1:02} 10:{i // 60:02}:{i % 60:02}" for i in range(1000)]
    times = [ef.创建日期时间(s) for s in dates]
    rows = [{"编号": i, "时间": s, "状态": "正在配送"} for i, s in enumerate(dates)]
    records = [ef.json到文本(row) for row in rows]
    lines = [
        f"{s} 订单[{i:08}] 北京仓 已发货 192.0.2.{i % 250}:8080 数量={i % 40} "
        + ("邮编=100000 电话=010-12345678 手机=13900000000" if i % 50 == 0 else "自提")
        for i, s in enumerate(dates)
    ]
    log = "\n".join(lines)
    prices = [str(i) + ("", ".50", "e-2")[i % 3] for i in range(len(rows))]
    paths = [f"订单/上海仓/{i:08} 配送中.txt" for i in range(len(rows))]
    encoded = [quote(s) for s in paths]
    widths = [f"订单ＡＢＣ－{i:08}　数量：１２" for i in range(len(rows))]
    addresses = [f"service{i}@example.org" for i in range(len(rows))]
    phones = [f"139{i:08}" for i in range(len(rows))]

    def sort():
        items = ef.数组(range(len(rows) - 1, -1, -1))
        items.从小到大()
        return items.取所有成员()

    return {
        "整数转换": lambda: [ef.到整数(s) for s in prices],
        "数组排序": sort,
        "字典合并": lambda: ef.列表_合并为字典(dates, prices),
        "取文件名": lambda: [ef.文件_取文件名(s, False) for s in paths],
        "日期解析": lambda: [ef.创建日期时间(s).取时间戳() for s in dates],
        "日期排版": lambda: [t.到文本("YYYY年MM月DD日 HH:mm:ss") for t in times],
        "日期到时间戳": lambda: [ef.日期到时间戳(s) for s in dates],
        "JSON 写入": lambda: [ef.json到文本(row) for row in rows],
        "JSON 读取": lambda: [ef.json加载(s) for s in records],
        "手机与邮箱校验": lambda: (
            [ef.正则匹配手机号码(s) for s in phones],
            [ef.正则匹配邮箱(s) for s in addresses],
        ),
        "号码提取": lambda: (
            ef.文本_取电话号码(log),
            ef.文本_取手机号码(log),
            ef.文本_取邮政编码(log),
            ef.文本_取QQ号码(log),
            ef.文本_取身份证号码(log),
        ),
        "地址与端口": lambda: (ef.文本_取IP地址(log), ef.文本_取IP跟端口(log)),
        "批量取中间": lambda: ef.文本_取中间_批量(log, "[", "]"),
        "筛选字母与数字": lambda: (ef.文本区分_只取字母(log), ef.文本区分_只取数字(log)),
        "提取汉字": lambda: ef.文本_取出文本中汉字(log),
        "全角转半角": lambda: [ef.到半角(s) for s in widths],
        "半角转全角": lambda: [ef.到全角(s) for s in paths],
        "URL 编码": lambda: [ef.编码_URL编码(s) for s in paths],
        "URL 解码": lambda: [ef.编码_URL解码(s) for s in encoded],
    }


def core_sample(ef, root, imported, star):
    """在各自的解释器中计时，防止延迟导入的代码串到另一个版本。"""
    from hashlib import sha256

    assert Path(ef.__file__).resolve().parent == Path(root) / "pyefun"
    tasks = core_cases(ef)
    results = {name: task() for name, task in tasks.items()}
    digest = sha256(repr((ef.__all__, results)).encode()).hexdigest()

    def batch():
        for task in tasks.values():
            task()

    times = {"导入根包": imported, "含星号导入": star}
    times.update({name: measure(task, ())() for name, task in tasks.items()})
    times["整批实测"] = measure(batch, ())()
    print(json.dumps([digest, times]))


# 只导入 sys 和 time 后开始计时。默认加 -S，选装环境在计时外核实日期对象。
_CORE = """
import sys, time
sys.path.insert(0, sys.argv[1])
start = time.perf_counter_ns()
import pyefun
imported = time.perf_counter_ns()
exec("from pyefun import *", {})
star = time.perf_counter_ns()
sys.path.insert(0, sys.argv[2])
from benchmark import core_sample
if not sys.flags.no_site:
    import pendulum
    if not isinstance(pyefun.创建日期时间("2026-12-01").datetime(), pendulum.DateTime):
        raise RuntimeError("未使用选定的 Pendulum 日期实现")
core_sample(pyefun, sys.argv[1], (imported - start) / 1000, (star - start) / 1000)
"""


def compare_core(previous: Path, backend: str):
    flags = ["-I"] if backend == "pendulum" else ["-I", "-S"]
    samples = [[], []]
    digest = None
    for i in range(7):
        for j in (i % 2, 1 - i % 2):
            path = (previous, ROOT)[j]
            result, sample = json.loads(
                subprocess.check_output(
                    [sys.executable, *flags, "-X", "utf8", "-c", _CORE, path, ROOT / "scripts"]
                )
            )
            if digest is not None and result != digest:
                raise ValueError("根包公开清单或批处理结果不一致")
            digest = result
            samples[j].append(sample)
    for name in samples[0][0]:
        a, b = (statistics.median(s[name] for s in group) for group in samples)
        label = "新进程" if name in ("导入根包", "含星号导入") else "1000 条订单"
        print(f"| {name} | {label} | {a:.2f} | {b:.2f} | {a / b:.2f}× |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--core",
        nargs="?",
        const="stdlib",
        choices=("stdlib", "pendulum"),
        help="实测冷启动和订单批处理，默认仅用标准库，可指定 pendulum 对照选装环境",
    )
    parser.add_argument("--base", help="本地可信的 Git 版本，默认用各自优化前的基线")
    args = parser.parse_args()
    backend = ""
    if args.core == "pendulum":
        from importlib.metadata import PackageNotFoundError, version

        try:
            backend = " Pendulum " + version("pendulum")
        except PackageNotFoundError:
            parser.error(
                "缺少 Pendulum，请使用 uv run --locked --group verify python scripts/benchmark.py --core pendulum"
            )
    default = "15f32f23e5ff28e9d17ca9559afc0ccf344af5be" if args.core else BASE
    base = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", (args.base or default) + "^{commit}"],
        cwd=ROOT,
        text=True,
    ).strip()
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", base, "pyefun", "pyproject.toml"], cwd=ROOT
    )
    with TemporaryDirectory() as checkout, TemporaryDirectory() as data:
        with zipfile.ZipFile(io.BytesIO(archive)) as files:
            files.extractall(checkout)
        print(
            platform.python_implementation(),
            platform.python_version(),
            platform.system(),
            base[:7] + backend,
        )
        print("| 命令 | 输入 | 基线 μs | 当前 μs | 基线 / 当前 |")
        print("| --- | --- | ---: | ---: | ---: |")
        if args.core:
            compare_core(Path(checkout).resolve(), args.core)
            return
        (old, old_table), (new, new_table) = load(Path(checkout).resolve()), load(ROOT)
        assert old.__all__ == new.__all__
        for name, label, inputs in cases(Path(data)):
            before, after = getattr(old, name), getattr(new, name)
            compare(name, label, inputs, before, after)
        compare_excel(Path(data) / "订单.xlsx", old_table, new_table)


if __name__ == "__main__":
    main()
