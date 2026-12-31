"""离线 WebDriver 替身验证，真实浏览器只在手动传入地址后启动。"""

import importlib
import sys
from unittest.mock import Mock

import pytest


def test_缺少浏览器依赖时提示安装扩展(monkeypatch):
    monkeypatch.setitem(sys.modules, "selenium", None)
    for 名称 in ("pyefun.seleniumUtil", "pyefun.seleniumUtil.seleniumUtil"):
        monkeypatch.delitem(sys.modules, 名称, raising=False)
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[automation\]") as 错误:
        importlib.import_module("pyefun.seleniumUtil")
    assert 错误.value.name == "selenium"


def test_键盘常量保留功能键顺序和中英文别名():
    pytest.importorskip("selenium")
    from selenium.webdriver.common.keys import Keys

    from pyefun import seleniumUtil as 按键

    for i in range(1, 13):
        assert getattr(按键, f"键盘_F{i}") == getattr(Keys, f"F{i}")
    assert 按键.键盘_回车 == Keys.ENTER != Keys.RETURN
    assert 按键.键盘_退格 == Keys.BACKSPACE
    assert 按键.键盘_META == 按键.键盘_COMMAND == Keys.META
    assert 按键.键盘_ESC == 按键.键盘_ESCAPE == Keys.ESCAPE
    assert 按键.键盘_空格 == 按键.键盘_SPACE == Keys.SPACE


def test_查找等待与切换():
    pytest.importorskip("selenium")
    from selenium.webdriver.common.by import By

    from pyefun.seleniumUtil import 浏览器类

    browser = 浏览器类()
    driver = browser.浏览器 = Mock()
    driver.find_elements.return_value = []
    assert browser.取元素从id("不存在") is False
    driver.find_elements.assert_called_once_with(By.ID, "不存在")
    element = Mock(text="结果")
    driver.find_elements.return_value = [element]
    wrapper = browser.取元素从id("名称")
    assert wrapper.输入("pyefun")
    element.send_keys.assert_called_with("pyefun")
    assert wrapper.点击()
    assert browser.取元素从class_name("result")[0].取文本() == "结果"
    driver.find_elements.assert_called_with(By.CLASS_NAME, "result")
    element.is_displayed.return_value = True
    driver.find_element.return_value = element
    assert browser.等待元素显示(0, "result")
    assert browser.等待元素加载(1, "id", 0)
    with pytest.raises(ValueError):
        browser.等待元素加载(8)
    browser.切换页面("窗口")
    driver.switch_to.window.assert_called_once_with("窗口")
    browser.置上一层Frame框架()
    driver.switch_to.parent_frame.assert_called_once_with()
    browser.置最外层Frame框架()
    driver.switch_to.default_content.assert_called_once_with()
    browser.新建页面("https://example.invalid/中文")
    assert driver.execute_script.call_args.args[1] == "https://example.invalid/中文"
    browser.退出()
    driver.quit.assert_called_once_with()


def test_本地与远程驱动(monkeypatch):
    pytest.importorskip("selenium")
    from pyefun.seleniumUtil import browserUtil, seleniumUtil

    chrome = Mock()
    monkeypatch.setattr(seleniumUtil.webdriver, "Chrome", chrome)
    browser = seleniumUtil.浏览器类()
    browser.打开chrome(驱动路径="path/chromedriver")
    assert chrome.call_args.kwargs["service"].path == "path/chromedriver"
    remote = Mock()
    monkeypatch.setattr(seleniumUtil.webdriver, "Remote", remote)
    assert browser.获取远程chrome() == remote.return_value
    assert "options" in remote.call_args.kwargs
    response = Mock()
    response.json.return_value = {"value": {"ready": True}}
    monkeypatch.setattr(browserUtil.requests, "get", Mock(return_value=response))
    assert browser.远程浏览器是否就绪()
    response.json.return_value = {}
    assert not browser.远程浏览器是否就绪()


def test_Chrome内容设置与首次运行不会覆盖彼此(monkeypatch):
    pytest.importorskip("selenium")
    from pyefun.seleniumUtil import 浏览器类

    浏览器 = 浏览器类()
    启动 = Mock()
    monkeypatch.setattr(浏览器, "获取本地chrome", 启动)
    assert 浏览器.打开chrome(
        禁用弹窗=True,
        禁止Javascript=True,
        初始运行=True,
        禁用JAVA=True,
        禁止加载图片=True,
        user_agent="PyEfun Test",
        编码="lang=zh-CN",
    )
    驱动路径, 选项 = 启动.call_args.args
    assert 驱动路径 == "chromedriver"
    assert {
        "--force-first-run",
        "--disable-java",
        "--user-agent=PyEfun Test",
        "--lang=zh-CN",
    } <= set(选项.arguments)
    assert all(参数.startswith("--") for 参数 in 选项.arguments)
    assert "--disable-popup-blocking" not in 选项.arguments
    额外 = 选项.experimental_options
    assert set(额外["excludeSwitches"]) == {
        "enable-automation",
        "disable-popup-blocking",
        "no-first-run",
    }
    assert 额外["prefs"]["profile.default_content_setting_values.popups"] == 2
    assert 额外["prefs"]["profile.managed_default_content_settings.images"] == 2
    assert 额外["prefs"]["profile.managed_default_content_settings.javascript"] == 2
    assert 额外["prefs"]["profile.password_manager_enabled"] is False
    assert 额外["prefs"]["credentials_enable_service"] is False

    assert 浏览器.打开chrome(
        隐藏自动化提示=False, 禁止密码保存提示=False, user_agent="", 编码="--lang=en-US"
    )
    _, 默认 = 启动.call_args.args
    assert 默认.arguments == ["--incognito", "--lang=en-US"]
    assert "prefs" not in 默认.experimental_options
    assert "excludeSwitches" not in 默认.experimental_options


def 示例_浏览器(远程地址: str | None = None) -> None:
    """在专用浏览器环境手工运行，用本地页面演示输入与点击。"""
    from pyefun.seleniumUtil import 浏览器类

    browser = 浏览器类()
    if 远程地址:
        if not browser.远程浏览器是否就绪(远程地址):
            raise ConnectionError("远程浏览器未就绪")
        browser.获取远程chrome(远程地址)
    else:
        browser.打开chrome()
    try:
        browser.浏览网页(
            "data:text/html,<input id='kw'><button id='su' onclick='document.title=kw.value'>Go</button>",
            隐藏Navigator=False,
        )
        assert browser.等待元素加载(1, "kw", 5)
        browser.取元素从id("kw").输入("pyefun")
        browser.取元素从id("su").点击()
        assert browser.取页面标题() == "pyefun"
    finally:
        browser.退出()


def test_会话常用方法():
    pytest.importorskip("selenium")
    from pyefun.seleniumUtil import 浏览器类

    browser = 浏览器类()
    driver = browser.浏览器 = Mock()
    driver.title = "标题"
    driver.page_source = "内容"
    driver.current_url = "about:blank"
    driver.current_window_handle = "w"
    driver.window_handles = ["w"]
    assert browser.取页面标题() == "标题"
    assert browser.取页面链接() == "about:blank"
    assert browser.取页面源码() == "内容"
    assert browser.取所有页面句柄() == ["w"]
    assert browser.取当前页面句柄() == "w"
    assert browser.取名称() is driver.name
    actions = [
        ("关闭当前页面", "close", ()),
        ("全屏", "fullscreen_window", ()),
        ("置浏览器宽度高度", "set_window_size", (600, 400)),
        ("后退", "back", ()),
        ("前进", "forward", ()),
        ("刷新页面", "refresh", ()),
        ("最大化", "maximize_window", ()),
        ("最小化", "minimize_window", ()),
        ("添加Cookie", "add_cookie", ({"name": "abc", "value": "test"},)),
        ("删除指定Cookie", "delete_cookie", ("abc",)),
        ("删除所有Cookie", "delete_all_cookies", ()),
        ("置JS超时时间", "set_script_timeout", (1,)),
        ("置页面超时时间", "set_page_load_timeout", (3,)),
        ("置浏览器位置", "set_window_rect", (1, 2, 640, 480)),
    ]
    for method, remote, args in actions:
        assert getattr(browser, method)(*args) is True
        getattr(driver, remote).assert_called_once_with(*args)
    getters = [
        ("取窗口坐标", "get_window_position", ()),
        ("取窗口矩形", "get_window_rect", ()),
        ("取窗口宽度高度", "get_window_size", ()),
        ("取所有Cookie", "get_cookies", ()),
        ("取指定Cookie", "get_cookie", ("abc",)),
        ("运行JS", "execute_script", ("return 1",)),
        ("运行JS异步", "execute_async_script", ("return 2",)),
        ("窗口截图保存", "save_screenshot", ("a.png",)),
        ("截图保存", "get_screenshot_as_file", ("a.png",)),
        ("截图png", "get_screenshot_as_png", ()),
        ("截图base64", "get_screenshot_as_base64", ()),
    ]
    for method, remote, args in getters:
        proxy = getattr(driver, remote)
        assert getattr(browser, method)(*args) is proxy.return_value
        proxy.assert_called_once_with(*args)
    assert browser.浏览网页("about:blank", 隐藏Navigator=False)
    driver.get.assert_called_once_with("about:blank")
    assert browser.进入Frame页面("f")
    driver.switch_to.frame.assert_called_once_with("f")
    assert browser.退出Frame页面()
    driver.switch_to.default_content.assert_called_once_with()
    alert = driver.switch_to.alert
    assert browser.提示框置焦点() is alert
    assert browser.提示框取文本() is alert.text
    assert browser.提示框同意() and browser.提示框取消() and browser.提示框发送文本("测试")
    alert.accept.assert_called_once()
    alert.dismiss.assert_called_once()
    alert.send_keys.assert_called_once_with("测试")
    browser.置滚动条位置(5, 10)
    assert driver.execute_script.call_args.args[1:] == (5, 10)
    for method, axis in [
        ("滚动条靠左", "Left"),
        ("滚动条靠右", "Left"),
        ("滚动条靠顶", "Top"),
        ("滚动条靠底", "Top"),
    ]:
        assert getattr(browser, method)()
        assert "scroll" + axis in driver.execute_script.call_args.args[0]


def test_等待与定位():
    pytest.importorskip("selenium")
    from selenium.webdriver.common.by import By

    from pyefun.seleniumUtil import 浏览器类

    browser = 浏览器类()
    driver = browser.浏览器 = Mock()
    node = Mock()
    driver.find_elements.return_value = [node]
    locators = [
        By.CSS_SELECTOR,
        By.ID,
        By.NAME,
        By.LINK_TEXT,
        By.XPATH,
        By.CLASS_NAME,
        By.TAG_NAME,
        By.PARTIAL_LINK_TEXT,
    ]
    for i, by in enumerate(locators):
        assert browser.等待元素加载(i, "x", 0)
        driver.find_element.assert_called_with(by, "x")
        if by == By.ID:
            continue
        result = getattr(browser, "取元素从" + by.replace(" ", "_"))("x")
        assert result[0].元素 is node
        driver.find_elements.assert_called_with(by, "x")
    driver.find_element.return_value = False
    assert not browser.等待元素加载(等待秒数=0)
    driver.find_element.return_value = node
    node.is_displayed.return_value = False
    assert not browser.等待元素显示(0, "missing")


def test_元素操作(monkeypatch):
    pytest.importorskip("selenium")
    from pyefun.seleniumUtil import seleniumUtil as m

    driver, node = Mock(), Mock()
    elem = m.浏览器元素操作(driver, node)
    assert elem.取坐标() is node.location
    assert elem.取宽度高度() is node.size
    assert elem.取矩形() is node.rect
    assert elem.取标签名称() is node.tag_name
    assert elem.截图png() is node.screenshot_as_png
    assert elem.截图base64() is node.screenshot_as_base64
    assert elem.截图保存("a.png") is node.screenshot.return_value
    assert elem.清空() and elem.提交表单()
    node.clear.assert_called_once()
    node.submit.assert_called_once()
    assert elem.是否显示可见() is node.is_displayed.return_value
    assert elem.是否选中() is node.is_selected.return_value
    assert elem.是否启用() is node.is_enabled.return_value
    assert elem.取属性值("id") is node.get_attribute.return_value
    assert elem.取源码() is node.get_attribute.return_value
    node.get_attribute.assert_called_with("innerHTML")
    assert elem.取CSS属性值("color") is node.value_of_css_property.return_value
    for action, key in [("全选", "a"), ("复制", "c"), ("剪切", "x"), ("粘贴", "v")]:
        assert getattr(elem, "按下" + action)()
        node.send_keys.assert_called_with(m.键盘_CTRL, key)
    select = Mock()
    monkeypatch.setattr(m, "Select", Mock(return_value=select))
    for action, remote, args in [
        ("下拉框选择值", "select_by_value", ("v",)),
        ("下拉框选择索引", "select_by_index", (1,)),
        ("下拉框选择文本", "select_by_visible_text", ("选项",)),
        ("下拉框全部取消选中", "deselect_all", ()),
        ("下拉框取消选中值", "deselect_by_value", ("v",)),
        ("下拉框取消选中索引", "deselect_by_index", (1,)),
        ("下拉框取消选中文本", "deselect_by_visible_text", ("选项",)),
    ]:
        assert getattr(elem, action)(*args)
        getattr(select, remote).assert_called_once_with(*args)
    assert elem.下拉框取全部选中项() is select.all_selected_options
    assert elem.下拉框取列表项() is select.options
    assert elem.下拉框取选中项() is select.first_selected_option
    chain = Mock()
    monkeypatch.setattr(m, "ActionChains", Mock(return_value=chain))
    for action, remote, args, expected in [
        ("鼠标悬停", "move_to_element", (), (node,)),
        ("鼠标双击", "double_click", (), (node,)),
        ("鼠标右键按下", "context_click", (), (node,)),
        ("鼠标左键按住", "click_and_hold", (), (node,)),
        ("鼠标拖动", "drag_and_drop", (node,), (node, node)),
        ("鼠标拖动距离", "drag_and_drop_by_offset", (5, 6), (node, 5, 6)),
        ("鼠标原地偏移", "move_by_offset", (2, 3), (2, 3)),
        ("鼠标移到元素中间", "move_to_element", (), (node,)),
        ("鼠标移动", "move_to_element_with_offset", (5, 6), (node, 5, 6)),
        ("鼠标抬起", "release", (), (node,)),
        ("键盘指定输入", "send_keys_to_element", ("A",), (node, "A")),
    ]:
        assert getattr(elem, action)(*args)
        getattr(chain, remote).assert_called_with(*expected)
        getattr(chain, remote).return_value.perform.assert_called()


def test_浏览器环境(monkeypatch, tmp_path):
    pytest.importorskip("selenium")
    from selenium.common.exceptions import WebDriverException

    from pyefun.seleniumUtil import browserUtil as util
    from pyefun.seleniumUtil import seleniumUtil as m

    monkeypatch.setattr(util.webdriver, "Chrome", Mock())
    monkeypatch.setattr(util.webdriver, "Firefox", Mock())
    monkeypatch.setattr(util.webdriver, "Remote", Mock())
    assert util.浏览器_获取远程chrome() is util.webdriver.Remote.return_value
    assert util.浏览器_获取本地chrome() is util.webdriver.Chrome.return_value
    assert util.浏览器_自动获取chrome() is util.webdriver.Chrome.return_value
    assert m.浏览器类().获取本地Firefox() is util.webdriver.Firefox.return_value
    assert util.get_path_exists([str(tmp_path)]) == str(tmp_path)
    driver = Mock()
    driver.maximize_window.side_effect = WebDriverException
    util.浏览器窗口最大化(driver)
    driver.set_window_size.assert_called_once_with(1920, 1080)
    assert len(util.取md5("中文")) == 32
    monkeypatch.setattr(m.shutil, "which", lambda x: None)
    assert m.浏览器初始化本地环境() is None
