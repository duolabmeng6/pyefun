"""验证数值运算和舍入边界。"""

import random

import pytest

from pyefun.核心支持库 import 算数运算 as 算
from pyefun.核心支持库 import 类型转换
from pyefun.核心支持库.类型转换 import 到整数


def test_舍入():
    assert 算.四舍五入(123.144, 2) == 123.14
    assert 算.四舍五入(123.146, 2) == 123.15
    assert 算.四舍五入(2.5, 0) == 2.0
    assert 算.四舍五入(35, -1) == 40
    assert 算.保留位数(1) == "1.00"
    assert 算.保留位数(0.75, 1) == "0.8"
    assert 算.取整(100.111) == 100
    assert 算.取整(-7.8) == -7
    assert 算.向下取整(-7.8) == -8
    assert 算.向上取整(-7.8) == -7
    with pytest.raises(ValueError):
        算.取整("7.8")


@pytest.mark.parametrize(
    "数,结果",
    [
        ("8852791.5", 8852791),
        ("-8852791.5", -8852791),
        ("8852791.5123456789", 8852791),
        ("-8852791.5123456789", -8852791),
        ("+8852791.5", 8852791),
        (8852791.5, 8852791),
    ],
)
def test_数值转换(数, 结果):
    assert 到整数(数) == 算.取整数(数) == 结果


def test_小数和科学计数法不先触发整数解析异常(monkeypatch):
    参数 = []

    def 转整数(输入):
        参数.append(输入)
        return int(输入)

    monkeypatch.setattr(类型转换, "int", 转整数, raising=False)
    for 原文 in ("-127e-1", "+1_27E-1", " １２７e-１ ", "12.70"):
        assert 到整数(原文) == int(float(原文))
    assert 参数 == [-12.7, 12.7, 12.7, 12.7]


def test_整数转换不改变子类定义的转换顺序():
    class 金额(str):
        def __int__(self):
            return 8

    assert 到整数(金额("4e2")) == 到整数(金额("9.8")) == 8
    assert 到整数(b"12.70") == 算.取整数(b"127e-1") == 算.取整数(b"127E-1") == 12
    assert 到整数(b"9007199254740993") == 到整数("+9_007_199_254_740_993") == 9007199254740993


def test_数学函数():
    assert 算.取绝对值(-1) == 1
    assert 算.取绝对值(-0.1) == 算.取绝对值(0.1) == 0.1
    assert 算.求次方(4, 2) == 16
    assert 算.求平方根(2) == pytest.approx(1.4142135623730951)
    assert 算.求余弦(30) == pytest.approx(0.15425144988758405)
    assert 算.求反正切(30) == pytest.approx(1.5374753309166493)
    assert 算.求正切(30) == pytest.approx(-6.405331196646276)
    assert 算.求正弦(30) == pytest.approx(-0.9880316240928618)
    assert 算.取最小数([0, -2]) == -2
    assert 算.取最大数(iter([-2, 1])) == 1
    with pytest.raises(ValueError):
        算.取最小数([])
    with pytest.raises(ValueError):
        算.求平方根(-1)


def test_随机种子可复现():
    原状态 = random.getstate()
    try:
        算.置随机数种子(0)
        第一轮 = [算.取随机数(0, 10) for _ in range(20)]
        算.置随机数种子(0)
        assert 第一轮 == [算.取随机数(0, 10) for _ in range(20)]
        assert 算.取随机数(1, 1) == 1
        with pytest.raises(ValueError):
            算.取随机数(2, 1)
    finally:
        random.setstate(原状态)
