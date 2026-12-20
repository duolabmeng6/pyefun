"""核对读者最常用的参数表、分册定位和返回说明。"""

import ast
import re
from importlib import import_module
from pathlib import Path

import pytest

import pyefun
from scripts import manual

手册 = Path(__file__).resolve().parents[1] / "docs" / "函数手册"


@pytest.mark.parametrize(
    "分册",
    [
        *manual.DOMAINS,
        "数据库",
        "调试",
        "编译器",
        "编码解码",
        "图像处理",
        "excel",
        "ffmpeg",
        "人工智能",
        "文件存储",
    ],
)
def test_总索引覆盖包的显式导出(分册):
    索引 = (手册 / manual.INDEX).read_text("utf-8")
    入口 = import_module(f"pyefun.{分册}")
    名称 = set(re.findall(rf"^\| \[(\w+)\]\({分册}\.md#", 索引, re.M))
    assert set(入口.__all__) <= 名称
    if 分册 in manual.DOMAINS:
        assert set(入口.__all__) <= set(pyefun.__all__)


def test_新增别名需要提供导入说明():
    入口 = manual.Module("pyefun.系统", ast.parse('__all__ = ["新别名"]'), True)
    with pytest.raises(ValueError, match="EXPORT_NOTES.*pyefun.系统.新别名"):
        manual.chapter("系统", [入口])


def test_总索引中的导入示例和同名接口():
    索引 = (手册 / manual.INDEX).read_text("utf-8")
    示例 = re.findall(r"`from (pyefun\.[\w.]+) import (\w+)`", 索引)
    接口 = {(包名, 名称): getattr(import_module(包名), 名称) for 包名, 名称 in 示例}
    assert 接口["pyefun.数据处理", "json到文本"] is pyefun.json到文本
    旧接口 = 接口["pyefun.核心支持库.类型转换", "json到文本"]
    assert 旧接口({"n": 2}) == '{"n": 2}'
    assert pyefun.json到文本({"n": 2}) == '{"n":2}'


def 条目(分册, 标题):
    正文 = (手册 / f"{分册}.md").read_text("utf-8")
    return 正文.split(f"# {标题}\n", 1)[1].split("\n#", 1)[0]


def test_配置加载能区分文本与文件():
    加载 = 条目("数据处理", "配置项.加载")
    assert "| `内容` | `str` | 必填 |" in 加载
    assert "**返回值**" in 加载 and "`配置项`" in 加载
    assert "self" not in 加载 and "设置.加载(" in 加载
    assert "| `文件路径` |" in 条目("数据处理", "配置项.加载从文件")
    assert '默认 `""`' in 条目("数据处理", "配置项.读配置项")
    assert "默认 `False`" in 条目("数据处理", "配置项.读配置项逻辑值")


def test_分册保留参数约束和示例():
    绘字 = 条目("图像处理", "图像操作类.绘制文本汉字")
    assert "`font`" in 绘字 and "仅限关键字" in 绘字 and "默认 `None`" in 绘字
    分割 = 条目("文本", "分割文本")
    assert "`ValueError`" in 分割 and "分隔符为空" in 分割 and ">>> " in 分割
    assert "Args:" not in 分割 and "Returns:" not in 分割
    assert "默认 `-1`" in 分割


def test_表格里的特殊类型和参数():
    解析 = 条目("数据处理", "环境变量_从文本中解析")
    assert "dict[str, str &#124; None]" in 解析
    assert "`**kwargs`" in 条目("基础", "数组.排序")
    assert "时区偏移会被保留" in 条目("时间", "日期时间.__init__")
    assert "| `MissingSectionHeaderError` |" in 条目("数据处理", "配置项.加载")


@pytest.mark.parametrize(
    ("说明", "问题"),
    [
        ("", "内容"),
        ("内容: ", "内容"),
        ("旧参数: INI 文本。", "旧参数"),
        ("内容: INI 文本。\n内容: 文件名。", "重复"),
    ],
)
def test_参数表拒绝遗漏空白过时或重复的说明(说明, 问题):
    源码 = f'def 加载(内容: str):\n    """合并配置。\n\nArgs:\n{说明}\n"""'
    模块 = manual.Module("配置", ast.parse(源码), False)
    with pytest.raises(ValueError, match=问题):
        manual.chapter("数据处理", [模块])


def test_表格按实际调用展示参数与失败结果():
    源码 = '''
@异常处理返回类型逻辑型
def 查找(文字: str, /, *候选: str, 下标: int = 0, **选项) -> int:
    """查找指定项。

    Args:
        文字: 检索文本。
        *候选: 可以传入 A|B。
        下标: 起始位置。
        **选项: 其他设置。
    """
'''
    模块 = manual.Module("文本工具", ast.parse(源码), False)
    正文, _ = manual.chapter("文本", [模块])
    assert "仅限位置，必填" in 正文 and "仅限关键字，默认 `0`" in 正文
    assert "A&#124;B" in 正文 and "其他设置。" in 正文
    assert "`False`" in 正文


def test_正则异常保留模块名():
    assert "| `re.error` |" in 条目("文本", "正则表达式.创建")


def test_日期类型同时适用于内置实现和兼容扩展():
    assert "`datetime.datetime` 或 `日期时间`" in 条目("时间", "日期时间.取时间间隔")
    assert "**返回值**　`datetime.datetime`" in 条目("时间", "日期时间.datetime")
    assert "`Iterable[datetime.datetime]`" in 条目("时间", "时间迭代")


def test_手册展开文件名和容器内的私有类型():
    assert "`str` 或 `os.PathLike[str]`" in 条目("文件", "读入文件")
    assert "`str` 或 `Literal[False]`" in 条目("编译器", "运行命令")
    assert "list[str &#124; tuple[str, ...]]" in 条目("文本", "正则表达式.搜索")
    assert "`Sequence[元素类型]`" in 条目("基础", "数组_取随机成员")


def test_类型栏不要求读者认识私有名称():
    for 页 in 手册.glob("*.md"):
        for 行 in 页.read_text("utf-8").splitlines():
            if 行.startswith("| `") and 行.count("|") == 5:
                类型 = 行.split("|")[2]
            elif 行.startswith(("**返回值**", "**属性类型**")):
                类型 = 行.split("　")[1]
            else:
                continue
            assert not re.search(r"\b_\w+", 类型), (页.name, 行)


def test_展开类型仅读取本模块声明且不执行表达式():
    源码 = '''
_值 = bytes | None
_动态 = 未定义的调用() | str

def 示例(数据: _动态) -> list[_值]:
    """读取数据。

    Args:
        数据: 读取对象。
    """
'''
    模块 = manual.Module("示例模块", ast.parse(源码), False)
    原树 = ast.dump(模块.tree)
    正文, _ = manual.chapter("文本", [模块])
    assert "list[bytes &#124; None]" in 正文
    assert "未定义的调用" not in 正文
    assert ast.dump(模块.tree) == 原树


def test_构造参数只在一个位置维护():
    源码 = '''
class 窗口:
    """创建应用窗口。

    Args:
        标题: 初始标题。
    """

    def __init__(self, 标题):
        """初始化。

        Args:
            标题: 标题文本。
        """
'''
    模块 = manual.Module("界面", ast.parse(源码), False)
    with pytest.raises(ValueError, match="界面.窗口.__init__.*标题"):
        manual.chapter("界面", [模块])


def test_分册目录可直接找到示例():
    页面 = (手册 / "数据处理.md").read_text("utf-8")
    导航 = 页面.split("## ", 1)[0]
    assert "[配置项.加载](#配置项加载)" in 导航
    assert "[json到文本](#json到文本)" in 导航
