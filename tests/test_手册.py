"""核对读者最常用的参数表、分册定位和返回说明。"""

from pathlib import Path

手册 = Path(__file__).resolve().parents[1] / "docs" / "函数手册"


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
