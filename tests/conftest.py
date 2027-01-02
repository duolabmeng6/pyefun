"""共享测试依赖。在 GitHub 检查页标出失败位置，避免把凭据或配置值写入注解。"""

import os

import pytest


@pytest.fixture(scope="module")
def xls():
    """把首次导入放在 Hypothesis 的单样本计时之外。各样本自行创建工作簿。"""
    for 模块 in ("openpyxl", "xlwt", "xlrd", "xlutils"):
        pytest.importorskip(模块)
    from pyefun.excel import excel_xlwr

    return excel_xlwr


def _注解(位置: str, 行号: int, 内容: str) -> None:
    if os.getenv("GITHUB_ACTIONS") == "true":
        安全内容 = 内容.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"\n::error file={位置},line={行号}::{安全内容}", flush=True)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.failed:
        文件, 行号, 名称 = report.location
        出错行号 = getattr(getattr(report.longrepr, "reprcrash", None), "lineno", None)
        _注解(文件, (行号 or 0) + 1, f"{名称} ({report.when}, line {出错行号})")


def pytest_collectreport(report: pytest.CollectReport) -> None:
    if report.failed:
        _注解(report.nodeid.split("::")[0], 1, "测试收集失败")
