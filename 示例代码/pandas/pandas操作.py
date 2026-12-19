"""使用 pandas 分别读取同目录的 CSV 和 XLSX 示例数据。"""

from pathlib import Path


class 数据分析:
    """按扩展名选择 pandas 读取函数。"""

    def __init__(self, 文件名: str | Path) -> None:
        import pandas

        扩展名 = Path(文件名).suffix.lower()
        if 扩展名 == ".xlsx":
            self.pd = pandas.read_excel(文件名)
        elif 扩展名 == ".csv":
            self.pd = pandas.read_csv(文件名)
        else:
            raise ValueError("示例仅读取 CSV 和 XLSX 文件")

    def __str__(self) -> str:
        return str(self.pd)


def 测试函数() -> None:
    for 名称 in ("stock_data.csv", "stock_data.xlsx"):
        数据 = 数据分析(Path(__file__).with_name(名称))
        print(名称, 数据.pd.shape)


if __name__ == "__main__":
    测试函数()
