"""从命令行运行并发示例，核对用户实际看到的返回值和进度。"""

import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("名称", ["线程池", "进程池", "协程池", "协程池Gevent"])
def test_进度按完成顺序递增至百分之百(名称, tmp_path):
    if 名称 == "协程池Gevent":
        pytest.importorskip("gevent")
    示例 = Path(__file__).resolve().parents[2] / "示例代码/线程池进程池协程池例子"
    运行 = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", 示例 / f"{名称}测试.py"],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )
    assert 运行.returncode == 0, 运行.stderr
    直接, 阻塞, 末尾 = 运行.stdout.split("完成数量 9\n")
    assert not 末尾
    预期 = [f"任务完成 {编号} b c" for 编号 in range(9)]
    assert sorted(直接.splitlines()) == 预期
    行 = 阻塞.splitlines()
    assert sorted(行[::2]) == 预期
    assert 行[1::2] == [f"进度 {步 / 9:.2%}" for 步 in range(1, 10)]
