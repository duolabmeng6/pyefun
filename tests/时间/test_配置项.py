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
