"""利用 dict.__missing__ 按需创建嵌套字典，允许使用点号读写。"""


class 灵活字典变量(dict):
    """读取缺失的键会创建子字典。与内置方法重名时请使用方括号。"""

    def __missing__(self, key: str):
        self[key] = type(self)()
        return self[key]

    def __getattr__(self, item: str):
        if item.startswith("_"):
            raise AttributeError(item)
        return self[item]

    def __setattr__(self, key: str, value: object) -> None:
        self[key] = value


if __name__ == "__main__":
    示例 = 灵活字典变量()
    示例.a.b = 1
    示例.b = 2
    print(示例["a"]["b"], 示例["b"])
