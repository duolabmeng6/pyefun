"""通过内存和临时文件检查 INI 操作。"""

import configparser

import pytest

from pyefun.核心易函数支持库.配置项 import 配置项


def test_合并和读写删除():
    配置 = 配置项("[启动]\n名称=旧值")
    assert 配置.加载("[启动]\n名称=新值") is 配置
    配置.写配置项("界面", "颜色", "红")
    assert 配置.取所有节名() == ["启动", "界面"]
    assert 配置.取所有项名("界面") == ["颜色"]
    assert 配置.取所有项名和值("启动") == [("名称", "新值")]
    assert 配置.取所有结果() == {"启动": {"名称": "新值"}, "界面": {"颜色": "红"}}
    assert 配置项(配置.取数据()).取所有结果() == 配置.取所有结果()
    assert 配置.删除配置项("界面", "颜色")
    assert not 配置.删除配置项("界面", "颜色")
    assert 配置.删除节名("界面")
    assert not 配置.删除节名("界面")
    assert 配置.保存() is None


def test_默认值和逻辑值():
    配置 = 配置项("[选项]\n启用=1\n关闭=0\n文本=true\n路径=%(不存在)s")
    配置.写配置项("DEFAULT", "名称", "默认")
    assert 配置.读配置项("选项", "名称") == "默认"
    assert 配置.读配置项("选项", "未知") == ""
    assert 配置.读配置项("其他", "未知", "备用") == "备用"
    assert 配置.读配置项逻辑值("选项", "启用")
    assert not 配置.读配置项逻辑值("选项", "关闭", 默认值=True)
    assert not 配置.读配置项逻辑值("选项", "文本")
    assert 配置.读配置项逻辑值("其他", "未知", 默认值=True)
    with pytest.raises(configparser.InterpolationMissingOptionError):
        配置.读配置项("选项", "路径")


def test_文件读写和失败后保留原路径(tmp_path):
    文件 = tmp_path / "项目.ini"
    文件.write_text("[界面]\n名称=示例\n", encoding="utf-8-sig")
    配置 = 配置项().加载从文件(文件)
    assert 配置.读配置项("界面", "名称") == "示例"
    with pytest.raises(FileNotFoundError):
        配置.加载从文件(tmp_path / "不存在.ini")
    配置.写配置项("界面", "名称", "新名称")
    配置.保存()
    assert 配置项().加载从文件(str(文件)).读配置项("界面", "名称") == "新名称"


@pytest.mark.parametrize(
    ("错误内容", "异常"),
    [
        ("[窗口]\n宽度=1024\n宽度=1300", configparser.DuplicateOptionError),
        ("[窗口]\n宽度=1024\n[窗口]", configparser.DuplicateSectionError),
        ("[窗口]\n宽度=1024\n缺少等号", configparser.ParsingError),
    ],
)
def test_合并失败保留原配置与写回位置(tmp_path, 错误内容, 异常):
    原件, 新件 = tmp_path / "甲.ini", tmp_path / "乙.ini"
    原件.write_text(
        "[DEFAULT]\n单位=px\n[窗口]\n宽度=800\n高度=600\n显示=%(宽度)s%(单位)s", encoding="utf-8"
    )
    内容 = "[DEFAULT]\n单位=pt\n[新增]\n开关=1\n" + 错误内容
    新件.write_text(内容, encoding="utf-8")
    设置 = 配置项().加载从文件(原件)
    窗口 = 设置["窗口"]
    with pytest.raises(异常):
        设置.加载从文件(新件)
    assert 设置.文件路径 == 原件
    assert 窗口["显示"] == "800px"
    assert 设置.取所有节名() == ["窗口"]
    设置.写配置项("窗口", "高度", "720")
    设置.保存()
    另读 = 配置项().加载从文件(原件)
    assert 另读["窗口"]["显示"] == "800px"
    assert 另读["窗口"]["高度"] == "720"
    assert 新件.read_text(encoding="utf-8") == 内容


def test_加载失败不留下半个节且成功合并保留插值():
    设置 = 配置项()
    with pytest.raises(configparser.DuplicateOptionError):
        设置.加载("[窗口]\nName=旧\nNAME=新")
    assert 设置.取所有节名() == []
    设置.加载("[DEFAULT]\n目录=文档\n[窗口]\n标题=%(名称)s")
    assert 设置.加载("[窗口]\n名称=今天") is 设置
    assert 设置["窗口"]["标题"] == "今天"
    assert 设置.加载("[DEFAULT]\n目录=资料")["窗口"]["目录"] == "资料"
    设置.optionxform = str
    设置.加载("[窗口]\nName=甲\nNAME=乙")
    assert 设置["窗口"]["Name"] == "甲"


def test_配置保存编码失败不清空旧文件(tmp_path):
    文件 = tmp_path / "设置.ini"
    文件.write_text("[窗口]\n宽度=800", encoding="utf-8")
    原件 = 文件.read_bytes()
    设置 = 配置项().加载从文件(文件)
    设置.写配置项("窗口", "备注", chr(0xDCFF))
    with pytest.raises(UnicodeEncodeError):
        设置.保存()
    assert 文件.read_bytes() == 原件
    assert list(tmp_path.iterdir()) == [文件]


def test_加载只解析一次并保持节引用和原始插值():
    配置 = 配置项("[DEFAULT]\n根目录=旧\n[窗口]\n宽度=800")
    窗口, 默认 = 配置["窗口"], 配置.defaults()
    读过 = []

    def 原名(键):
        读过.append(键)
        return 键

    配置.optionxform = 原名
    配置.加载("[DEFAULT]\n根目录=新\n[窗口]\nTitle=%(根目录)s\ntitle=100%\n[仓库]\n编号=2")
    assert 读过 == ["根目录", "Title", "title", "编号"]
    assert 配置["窗口"] is 窗口 and 默认 is 配置.defaults()
    assert (窗口["宽度"], 窗口["Title"], 配置["仓库"]["根目录"]) == ("800", "新", "新")
    assert 配置.get("窗口", "title", raw=True) == "100%"
    with pytest.raises(configparser.InterpolationSyntaxError):
        _ = 窗口["title"]
    配置.加载("[DEFAULT]\n根目录=更新")
    assert 窗口["Title"] == 配置["仓库"]["根目录"] == "更新"


def test_首次载入失败可原样重试():
    配置 = 配置项()
    默认 = 配置.defaults()
    with pytest.raises(configparser.DuplicateOptionError):
        配置.加载("[DEFAULT]\n门店=东\n[第一批]\n数量=2\n数量=3")
    assert 默认 is 配置.defaults() and not 默认 and not 配置.sections()
    配置.加载("[第一批]\n数量=3")
    assert 配置.取所有结果() == {"第一批": {"数量": "3"}}
