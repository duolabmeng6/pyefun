"""使用临时变量验证 .env 的解析和覆盖约定。"""

import sys

import pytest

from pyefun.核心易函数支持库.环境变量 import (
    取环境变量,
    取系统所有环境变量,
    环境变量_从文本中加载至系统,
    环境变量_从文本中解析,
    环境变量_获取,
    环境变量_设置,
    置环境变量,
)


def test_进程变量和别名(monkeypatch):
    变量名 = "PYEFUN_TEST_VALUE"
    monkeypatch.setenv(变量名, "")
    monkeypatch.delenv(变量名)
    assert 取环境变量(变量名) is None
    assert 置环境变量(变量名, "初值") == "初值"
    assert 环境变量_设置(变量名, "新值") == "初值"
    assert 取系统所有环境变量()[变量名] == 环境变量_获取(变量名) == "初值"


def test_解析插值不写入环境(monkeypatch):
    monkeypatch.setenv("PYEFUN_HOST", "旧值")
    结果 = 环境变量_从文本中解析(
        "PYEFUN_HOST=example.org\nPYEFUN_URL=${PYEFUN_HOST}/app\nPYEFUN_EMPTY"
    )
    assert 结果 == {
        "PYEFUN_HOST": "example.org",
        "PYEFUN_URL": "example.org/app",
        "PYEFUN_EMPTY": None,
    }
    assert 取环境变量("PYEFUN_HOST") == "旧值"


def test_覆盖和保留已有变量(monkeypatch):
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.setenv("PYEFUN_TEST_VALUE", "旧值")
    文本 = "PYEFUN_TEST_VALUE=新值"
    assert 环境变量_从文本中加载至系统(文本, 覆盖=False)
    assert 取环境变量("PYEFUN_TEST_VALUE") == "旧值"
    assert 环境变量_从文本中加载至系统(文本)
    assert 取环境变量("PYEFUN_TEST_VALUE") == "新值"


def test_缺少可选依赖只影响解析(monkeypatch):
    monkeypatch.setitem(sys.modules, "dotenv", None)
    monkeypatch.setenv("PYEFUN_TEST_VALUE", "可读")
    assert 取环境变量("PYEFUN_TEST_VALUE") == "可读"
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[config\]"):
        环境变量_从文本中解析("A=1")
