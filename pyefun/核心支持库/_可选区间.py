"""只在选装 Pendulum 的环境中按需加载。"""

from collections.abc import Iterator

from pendulum import DateTime, Interval


class _兼容区间(Interval):
    """保留 Pendulum 区间操作和序列化能力，限制不能向终点前进的步长。"""

    def range(self, unit: str, amount: int = 1) -> Iterator[DateTime]:
        if amount <= 0:
            raise ValueError("迭代步长必须为正数")
        yield from super().range(unit, amount)
