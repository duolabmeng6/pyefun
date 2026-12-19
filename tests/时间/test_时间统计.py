"""通过可控的时间读数验证分段计时，不在测试中等待。"""

from unittest.mock import patch

import pytest

from pyefun.核心易函数支持库.时间统计 import 时间统计, 计时器


def test_分段和总耗时互不影响(capsys):
    with patch("time.perf_counter", side_effect=[0, 0.125, 0.25, 1.25, 2, 2.5, 3]):
        with 计时器() as 计时:
            assert 计时.取毫秒() == 125
            assert 计时.取总耗时() == 250
            assert 计时.取秒() == 1.125
            计时.开始()
            assert 计时.取耗时() == 500
        assert 计时.取总耗时() == 3000
    assert capsys.readouterr().out == ""


def test_命名计时输出与异常传播(capsys):
    with (
        patch("time.perf_counter", side_effect=[0, 0.25, 0.75, 1]),
        pytest.raises(RuntimeError, match="中断"),
        时间统计("复制") as 计时,
    ):
        assert 计时.取耗时("读取") == 250
        assert 计时.取毫秒() == 500
        raise RuntimeError("中断")
    输出 = capsys.readouterr().out
    assert "时间统计: 复制 读取 250ms" in 输出
    assert "时间统计: 复制 500ms" in 输出
    assert "时间统计: 复制 结束 1000ms" in 输出
