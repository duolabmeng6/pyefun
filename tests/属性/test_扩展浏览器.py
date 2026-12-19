"""只操作 WebDriver 替身，验证 Selenium 4 的元素定位、等待和页面操作。"""

from unittest.mock import Mock, patch

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

定位方式 = (
    "css_selector",
    "id",
    "name",
    "link_text",
    "xpath",
    "class_name",
    "tag_name",
    "partial_link_text",
)


@given(编号=st.integers(0, 7), 查询=st.text(max_size=24), 数量=st.integers(0, 6))
@example(编号=1, 查询="不存在", 数量=0)
@example(编号=1, 查询="名称", 数量=2)
@example(编号=7, 查询="链接", 数量=3)
@settings(deadline=None)
def test_直接定位与等待使用相同策略且保留元素顺序(编号, 查询, 数量):
    """c328ff8 迁移至 Selenium 4。按 ID 取首个元素，其余方式返回全部匹配。"""
    pytest.importorskip("selenium")
    from selenium.common.exceptions import NoSuchElementException
    from selenium.webdriver.common.by import By

    from pyefun.seleniumUtil import 浏览器类

    浏览器 = 浏览器类()
    驱动 = 浏览器.浏览器 = Mock()
    元素 = [object() for _ in range(数量)]
    驱动.find_elements.return_value = 元素
    方式 = 定位方式[编号]
    策略 = getattr(By, 方式.upper())
    结果 = getattr(浏览器, "取元素从" + 方式)(查询)
    驱动.find_elements.assert_called_once_with(策略, 查询)
    if 方式 == "id":
        if 数量:
            assert 结果.元素 is 元素[0] and 结果.浏览器 is 驱动
        else:
            assert 结果 is False
    else:
        assert [项.元素 for 项 in 结果] == 元素
        assert all(项.浏览器 is 驱动 for 项 in 结果)

    if 元素:
        驱动.find_element.return_value = 元素[0]
    else:
        驱动.find_element.side_effect = NoSuchElementException
    # Windows 的单调时钟可能连续返回相同值，Selenium 此时会再轮询一次。
    with patch("selenium.webdriver.support.wait.time") as 时钟:
        时钟.monotonic.side_effect = [0, 1]
        assert 浏览器.等待元素加载(编号, 查询, 等待秒数=0) is bool(元素)
        时钟.sleep.assert_not_called()
    驱动.find_element.assert_called_once_with(策略, 查询)


@given(
    片段=st.text("ab0 中文🌱'()", max_size=30),
    横向=st.integers(-1000, 1000),
    纵向=st.integers(-1000, 1000),
)
@example(片段="O'Neil 的资料", 横向=30, 纵向=70)
@settings(deadline=None)
def test_新建页面与滚动仅改变脚本参数(片段, 横向, 纵向):
    pytest.importorskip("selenium")
    from pyefun.seleniumUtil import 浏览器类

    浏览器 = 浏览器类()
    驱动 = 浏览器.浏览器 = Mock()
    地址 = "about:blank#" + 片段
    浏览器.新建页面("about:blank")
    浏览器.新建页面(地址)
    浏览器.置滚动条位置()
    浏览器.置滚动条位置(横向, 纵向)
    初始, 新页, 原点, 滚动 = 驱动.execute_script.call_args_list
    assert 新页.args == (初始.args[0], 地址)
    assert 滚动.args == (原点.args[0], 横向, 纵向)
