"""演示异常装饰器如何处理越界、缺少键、格式错误和除零。"""

from pyefun import 异常处理返回类型逻辑型


@异常处理返回类型逻辑型
def 读取首项(列表: list):
    return 列表[0]


@异常处理返回类型逻辑型
def 读取姓名(记录: dict):
    return 记录["姓名"]


@异常处理返回类型逻辑型
def 读取数字(文本: str) -> int:
    return int(文本)


@异常处理返回类型逻辑型
def 计算单价(总价: float, 数量: int) -> float:
    return 总价 / 数量


if __name__ == "__main__":
    读取首项([])
    读取姓名({})
    读取数字("一")
    计算单价(10, 0)
