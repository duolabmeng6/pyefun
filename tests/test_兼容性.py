"""核对旧脚本依赖的关键字、默认值、领域入口和可选依赖边界。"""

import builtins
import importlib
import importlib.metadata
import inspect
import runpy
import subprocess
import sys
import tomllib
from pathlib import Path
from unittest.mock import Mock

import pytest

import pyefun as ef
from pyefun.核心支持库 import 类型转换

_项目 = Path(__file__).resolve().parents[1]


def test_八个领域复用根包对象():
    已导出 = set()
    for 领域 in ("基础", "并发", "数据处理", "文件", "文本", "时间", "系统", "网络"):
        模块 = importlib.import_module(f"pyefun.{领域}")
        assert len(模块.__all__) == len(set(模块.__all__))
        for 名称 in 模块.__all__:
            assert getattr(模块, 名称) is getattr(ef, 名称), (领域, 名称)
        已导出.update(模块.__all__)
    assert 已导出 == set(ef.__all__)


def test_未安装发行包时读取源码版本(monkeypatch):
    def 缺少元数据(包名):
        assert 包名 == "pyefun"
        raise importlib.metadata.PackageNotFoundError(包名)

    monkeypatch.setattr(importlib.metadata, "version", 缺少元数据)
    入口 = runpy.run_module("pyefun.__init__")
    with (_项目 / "pyproject.toml").open("rb") as 文件:
        assert 入口["__version__"] == tomllib.load(文件)["project"]["version"]
    assert 入口["取文本长度"]("你好") == 2


def test_只取文本不加载网络进程池或发行包元数据(tmp_path):
    脚本 = """
import sys
sys.path.insert(0, sys.argv[1])
import pyefun as ef

assert {"文本", "取文本左边", "线程池", "__version__"} <= set(dir(ef))
assert len(ef.__all__) == len(set(ef.__all__))
assert not any(n.startswith("pyefun.核心") for n in sys.modules)
from pyefun import 取文本左边
assert 取文本左边("春夏", 1) == "春"
assert 取文本左边 is ef.文本.取文本左边 is vars(ef)["取文本左边"]
assert not {"http.cookiejar", "multiprocessing.pool", "importlib.metadata"} & sys.modules.keys()
assert "pyefun.核心支持库.编码转换" not in sys.modules
assert "pyefun.核心易函数支持库.文本操作实用函数" not in sys.modules

assert ef.数组 is ef.基础.数组
assert ef.取环境变量 is ef.数据处理.取环境变量
assert "pyefun.核心易函数支持库.配置项" not in sys.modules
assert "pyefun.核心支持库.日期时间操作" not in sys.modules
assert ef.json加载('{"数量": 3}') == {"数量": 3}
assert "pyefun.核心易函数支持库.配置项" not in sys.modules
assert ef.日期时间("2024-02-29").到文本("YYYY-MM-DD") == "2024-02-29"
assert "pyefun.核心支持库.时钟" not in sys.modules
assert "pyefun.核心易函数支持库.时间统计" not in sys.modules
with ef.线程池(1) as 池:
    assert 池.投递任务(sum, [2, 3]).result() == 5
assert "pyefun.核心易函数支持库.进程池" not in sys.modules
assert ef.异常显示信息 == ef.系统.异常显示信息
assert "pyefun.核心易函数支持库.实用函数" not in sys.modules

from pyefun import __version__
assert __version__ == ef.__version__ == vars(ef)["__version__"]
assert not {"http.cookiejar", "multiprocessing.pool"} & sys.modules.keys()

# 使用者在本地筛选领域名单，不应改变稍后首次加载的旧入口。
原名单 = ef.文件.__all__[:]
ef.文件.__all__.clear()
from pyefun.核心支持库 import 磁盘操作
assert 磁盘操作.__all__ == sorted(原名单)
ef.文件.__all__.extend(原名单)

from pyefun import *
assert 取文本左边 is ef.取文本左边
assert 线程池 is ef.并发.线程池 and eRequests is ef.网络.eRequests
assert not {"requests", "pendulum"} & sys.modules.keys()
assert 网址_取域名("https://example.org/a") == "example.org"
assert "http.cookiejar" not in sys.modules

from typing import get_type_hints
from pyefun.核心易函数支持库 import 网络请求
assert {"CookieJar", "LWPCookieJar"} <= set(dir(网络请求))
assert "http.cookiejar" not in sys.modules
返回类型 = get_type_hints(ehttp响应类.cookies.fget)["return"]
from http import cookiejar
assert 返回类型 is 网络请求.CookieJar is cookiejar.CookieJar
assert 网络请求.LWPCookieJar is cookiejar.LWPCookieJar
assert "requests" not in sys.modules
"""
    subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-X", "utf8", "-c", 脚本, str(_项目)],
        cwd=tmp_path,
        check=True,
        timeout=20,
    )


def test_独立执行旧网络模块可直接查找标准库类():
    from http.cookiejar import CookieJar, LWPCookieJar

    路径 = _项目 / "pyefun/核心易函数支持库/网络请求.py"
    入口 = runpy.run_path(str(路径))
    assert 入口["CookieJar"] is CookieJar and 入口["LWPCookieJar"] is LWPCookieJar


def test_隔离解释器仅用标准库执行旧式脚本(tmp_path):
    # 跳过 site 和用户路径，避免当前开发环境已安装的扩展掩盖过早导入。
    脚本 = """
import sys
sys.path.insert(0, sys.argv[1])
from pyefun import *
assert 取文本左边(欲取其部分的文本="春夏秋冬", 欲取出字符的数目=2) == "春夏"
assert 文本_取左边(需取文本="春夏秋冬", 欲寻找的文本="秋") == "春夏"
assert 文本编码转换("中文".encode(), "utf-8", "gbk") == "中文".encode("gbk")
assert json加载(json到文本(data={"词语": 分割文本("春,秋")})) == {"词语": ["春", "秋"]}
assert not ({"requests", "pendulum", "ujson", "dotenv", "chardet", "pypinyin"} & sys.modules.keys())
"""
    执行 = subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-X", "utf8", "-c", 脚本, str(_项目)],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
        timeout=20,
        check=True,
    )
    assert 执行.stdout == ""
    assert not list(tmp_path.iterdir())


def test_配置解析器内部导入失败时保留实际模块名(monkeypatch):
    原导入 = builtins.__import__
    缺失 = ModuleNotFoundError("缺少解析组件", name="dotenv.parser")

    def 模拟导入(name, *args, **kwargs):
        if name == "dotenv":
            raise 缺失
        return 原导入(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", 模拟导入)
    with pytest.raises(ModuleNotFoundError) as 捕获:
        ef.环境变量_从文本中解析(env文件数据="PYEFUN_DEMO=ok")
    assert 捕获.value is 缺失


def test_环境变量别名保留空值且加载失败不覆盖(monkeypatch):
    名称 = "PYEFUN_COMPAT_DEMO"
    monkeypatch.setenv(名称, "")
    monkeypatch.setitem(sys.modules, "dotenv", None)
    for 写入 in (ef.置环境变量, ef.写环境变量, ef.环境变量_设置):
        assert 写入(环境变量名称=名称, 欲写入内容="候选") == ""
    with pytest.raises(ModuleNotFoundError, match=r"pyefun\[config\]"):
        ef.环境变量_从文本中加载至系统(env文件数据=f"{名称}=新值")
    assert ef.读环境变量(名称) == ef.取环境变量(名称) == ef.环境变量_获取(名称) == ""


def test_两种JSON默认格式与旧关键字可交叉读取(tmp_path):
    数据 = {"地址": "甲/乙", "标签": "<&>"}
    紧凑 = ef.json到文本(data=数据)
    普通 = 类型转换.json到文本(obj=数据)
    assert 紧凑 == r'{"地址":"甲\/乙","标签":"\u003c\u0026\u003e"}'
    assert 普通 == r'{"\u5730\u5740": "\u7532/\u4e59", "\u6807\u7b7e": "<&>"}'
    路径 = tmp_path / "中文目录" / "数据.json"
    assert ef.文件_写出(文件名=路径, 欲写入文件的数据=紧凑)
    assert 类型转换.json解析(obj=ef.读入文件(路径)) == 数据
    assert ef.文件_保存(文件名=路径, 欲写入文件的数据=普通)
    assert ef.json加载(data=ef.读入文本(路径)) == 数据


def test_空数组独立且默认插在末项之前():
    甲, 乙 = ef.数组(), ef.数组()
    甲.加入成员(object="结尾")
    甲.插入成员(object="开始")
    assert 甲.取所有成员() == ["开始", "结尾"]
    assert 甲.弹出成员() == "结尾"
    assert 乙.取所有成员() == []


def test_旧脚本省略参数时的默认行为(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert ef.文件_写出("照片/甲.jpg", b"image")
    assert ef.文件_写出("照片/索引.txt", "甲")
    assert [Path(文件).name for 文件 in ef.文件_枚举()] == ["甲.jpg"]
    assert ef.文件_取文件名("照片/甲.jpg") == "甲.jpg"
    assert ef.配置项().读配置项("文件", "类型") == ""
    assert ef.数组_转文本(["甲", "乙"]) == "甲\r\n乙"
    assert ef.保留位数(3) == "3.00"


@pytest.mark.parametrize(
    ("接口", "参数", "默认值"),
    [
        (ef.日期时间, "str", "now"),
        (ef.正则表达式类, "是否区分大小写", False),
        (ef.正则表达式类, "是否匹配多行", True),
        (ef.进程队列.获取数据, "超时", None),
        (ef.线程池, "投递任务时阻塞", True),
        (ef.删除目录, "递归删除", False),
        (ef.环境变量_从文本中加载至系统, "覆盖", True),
        (ef.设置_异常处理_显示信息, "显示信息", 2),
    ],
)
def test_有副作用的接口及兼容类型保留关键字默认值(接口, 参数, 默认值):
    声明 = inspect.signature(接口).parameters[参数]
    assert 声明.kind == inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert type(声明.default) is type(默认值)
    assert 声明.default == 默认值


def test_请求默认值与原始响应对象(monkeypatch):
    with ef.eRequests() as 客户端:
        请求 = Mock()
        monkeypatch.setattr(客户端.req, "request", 请求)
        响应 = 客户端.访问(
            url="https://example.invalid/path", 附加头信息="无效行\n:空键\nX-Tag: a:b"
        )
        assert 响应.Response is 请求.return_value
        assert 请求.call_args.args == ("GET", "https://example.invalid/path")
        请求头 = 请求.call_args.kwargs["headers"]
        assert 请求头["X-Tag"] == "a:b" and "" not in 请求头 and "无效行" not in 请求头
        assert 请求.call_args.kwargs["timeout"] == 15
        assert 请求.call_args.kwargs["allow_redirects"] is True
        assert 请求.call_args.kwargs["files"] is None
        assert 请求.call_args.kwargs["data"] == ""


@pytest.mark.parametrize("类型", ["TypeError", "AttributeError"])
def test_自定义异常信息保留原文(类型):
    assert ef.提示(类型, "字段内容不可用") == f"{类型}：字段内容不可用"


def test_目录枚举跳过扫描中消失的文件(tmp_path, monkeypatch):
    import os

    保留 = tmp_path / "保留.jpg"
    保留.write_bytes(b"test")
    with monkeypatch.context() as 替换:
        替换.setattr(os, "listdir", lambda 路径: ["已移走.jpg", 保留.name])
        assert ef.文件_枚举(tmp_path) == [str(保留)]


def test_线程启动失败后仍可等待(monkeypatch):
    from threading import Thread

    管理器 = ef.线程()
    with monkeypatch.context() as 替换:
        替换.setattr(Thread, "start", Mock(side_effect=RuntimeError("线程不足")))
        assert 管理器.启动线程(lambda: None) is False
    assert 管理器.取运行的线程数() == 0
    assert 管理器.等待线程结束(最长等待时间=1) is True


def test_查询服务成功但响应缺少地址字段(monkeypatch):
    from types import SimpleNamespace

    请求 = Mock(
        side_effect=[
            SimpleNamespace(状态码=200, 文本="{}"),
            SimpleNamespace(状态码=200, 文本='{"ip":"192.0.2.1"}'),
        ]
    )
    monkeypatch.setattr(ef.eRequests, "get", 请求)
    assert ef.网页_取外网IP() == "192.0.2.1"
    assert 请求.call_count == 2


def test_HTTP会话未能初始化时保留原异常(monkeypatch):
    import requests

    monkeypatch.setattr(requests, "Session", Mock(side_effect=OSError("初始化失败")))
    with pytest.raises(OSError, match="初始化失败"):
        ef.eRequests()


def test_根包与系统入口实时反映异常显示级别(capsys):
    from pyefun import 系统
    from pyefun.核心支持库 import 公用函数

    原级别 = 公用函数.异常显示信息
    try:
        ef.设置_异常处理_显示信息(显示信息=0)
        assert ef.异常显示信息 == 系统.异常显示信息 == 公用函数.异常显示信息 == 0
        assert ef.进制_二到十("无效") is False
        assert capsys.readouterr().out == ""
        系统.设置_异常处理_显示信息(1)
        assert ef.异常显示信息 == 系统.异常显示信息 == 公用函数.异常显示信息 == 1
        导入结果 = {}
        exec("from pyefun import *", 导入结果)
        assert 导入结果["异常显示信息"] == 1
        ef.设置_异常处理_显示信息()
        assert ef.异常显示信息 == 系统.异常显示信息 == 2
        assert 导入结果["异常显示信息"] == 1
    finally:
        公用函数.设置_异常处理_显示信息(原级别)

    for 模块 in (ef, 系统):
        with pytest.raises(AttributeError):
            getattr(模块, "不存在的兼容接口")


def test_独立wxefun可在初始化时从旧路径取回事件模块(monkeypatch, tmp_path):
    # 对应 wxefun 1977cfb 的 component/StaticText.py，在包尚未初始化完毕时回读。
    包 = tmp_path / "wxefun"
    包.mkdir()
    (包 / "__init__.py").write_text(
        "from .evt import 标签样式\nfrom pyefun.wxefun import evt\n", encoding="utf8"
    )
    (包 / "evt.py").write_text("标签样式 = object()\n", encoding="utf8")
    monkeypatch.syspath_prepend(str(tmp_path))
    for 名称 in ("wxefun", "wxefun.evt"):
        monkeypatch.delitem(sys.modules, 名称, raising=False)
    try:
        独立包 = importlib.import_module("wxefun")
        assert 独立包.evt.标签样式 is 独立包.标签样式
    finally:
        sys.modules.pop("wxefun", None)
        sys.modules.pop("wxefun.evt", None)


def test_未装独立wxefun时旧路径仍可单独导入(monkeypatch):
    monkeypatch.setitem(sys.modules, "wxefun", None)
    monkeypatch.setitem(sys.modules, "wxefun.evt", None)
    from pyefun import wxefun

    assert not hasattr(wxefun, "evt")
    assert not hasattr(wxefun, "窗口")
