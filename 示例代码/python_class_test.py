"""通过属性读写、描述符和 property 观察 Python 对象如何处理访问请求。"""


class 人类:
    """在默认属性操作前打印动作，也可作为其他类的描述符。"""

    名字 = ""

    def __getattr__(self, name: str):
        print("未找到属性", name)
        raise AttributeError(name)

    def __getattribute__(self, name: str):
        print("读取属性", name)
        return super().__getattribute__(name)

    def __setattr__(self, name: str, value: object) -> None:
        print("设置属性", name)
        super().__setattr__(name, value)

    def __delattr__(self, name: str) -> None:
        print("删除属性", name)
        super().__delattr__(name)

    def __dir__(self) -> list[str]:
        print("列出可访问的名称")
        return super().__dir__()

    def __get__(self, instance: object, owner: type):
        return self if instance is None else vars(instance).get("主人")

    def __set__(self, instance: object, value: object) -> None:
        vars(instance)["主人"] = value

    def __delete__(self, instance: object) -> None:
        del vars(instance)["主人"]


class 小猫:
    """使用描述符管理主人属性，用 property 管理颜色。"""

    主人 = 人类()

    def __init__(self) -> None:
        self._颜色 = ""

    @property
    def 颜色(self) -> str:
        return self._颜色

    @颜色.setter
    def 颜色(self, value: str) -> None:
        self._颜色 = value


if __name__ == "__main__":
    猫猫 = 小猫()
    猫猫.颜色 = "红色"
    猫猫.主人 = 人类()
    猫猫.主人.名字 = "小明"
    print(猫猫.主人.名字, 猫猫.颜色)
    del 猫猫.主人
