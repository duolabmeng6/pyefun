"""使用 `pyefun[tools]` 中的 ubelt 在终端显示迭代进度。"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import ubelt as ub


def 调试输出(obj: Any) -> None:
    """使用 ubelt 格式化对象并输出。

    Args:
        obj: 要格式化后写入标准输出的对象，如列表或嵌套字典。
    """
    data = ub.urepr(obj)
    print(data)


class 进度显示(ub.ProgIter):
    """包装可迭代对象或手动更新计数。信息级别从 0（静默）到 3（详细）。"""

    def __init__(
        self,
        迭代对象: Iterable | None = None,
        描述: str = "",
        总数: int | None = None,
        信息级别: int = 3,
        显示速率: bool = False,
        显示时间: bool = False,
        起始索引: int = 0,
        进度大小: int | None = None,
        启用: bool = True,
        输出在同一行: bool = True,
    ) -> None:
        """为迭代或手动计数设置进度条。

        Args:
            迭代对象: 要逐项处理的数据。省略时可调用 `开始()`、`下一步()` 和 `完成()` 手动计数。
            描述: 显示在进度前面的任务名称。
            总数: 预计迭代次数。省略时尝试从迭代对象获取长度。
            信息级别: 0 静默，1 同行刷新，2 换行且自动调整刷新频率，3 换行并逐步刷新。
            显示速率: 是否展示处理速度、计时和预计剩余时间。
            显示时间: 是否额外显示当前时刻，需同时启用显示速率。
            起始索引: 开始时已完成的计数，适合中断后继续。
            进度大小: 每次迭代包含的元素数量。按批次处理时用于换算每秒处理的元素数。
            启用: 底层的显示开关。ubelt 1.4 会用信息级别覆盖此选项，静默请设 `信息级别=0`。
            输出在同一行: 是否覆盖上一行。ubelt 1.4 优先按信息级别决定，同行刷新请设 `信息级别=1`。
        """
        super().__init__(
            iterable=迭代对象,
            total=总数,
            desc=描述,
            show_times=显示速率,
            show_wall=显示时间,
            verbose=信息级别,
            initial=起始索引,
            chunksize=进度大小,
            enabled=启用,
            clearline=输出在同一行,
        )

    def 下一步(self, 步数: int = 1, 强制显示: bool = False) -> None:
        """将已完成计数增加指定步数。

        Args:
            步数: 本次新完成的迭代次数。
            强制显示: 是否立即刷新，跳过常规刷新间隔。
        """
        self.step(inc=步数, force=强制显示)

    def 完成(self, 步数: int = 1, 强制显示: bool = False) -> None:
        """结束显示，保留旧参数但不增加计数。

        Args:
            步数: 兼容参数，不使用此值追加进度。
            强制显示: 兼容参数，不影响结束显示的方式。
        """
        self.end()

    def 开始(self) -> None:
        """开始计时与手动更新。"""
        self.begin()

    def 取进度(self) -> str:
        """返回当前格式化的进度文本。"""
        data = self.format_message()
        return data

    def 换行(self) -> None:
        """确保进度输出以换行结束。"""
        self.ensure_newline()

    def 输出(self, obj: Any) -> None:
        """在进度条外另起一行显示对象。

        Args:
            obj: 要在进度条外单独打印的对象。
        """
        self.ensure_newline()
        print(obj)

    def 附加输出(self, obj: Any) -> None:
        """设置附加文本或生成该文本的无参函数。

        Args:
            obj: 要附加到进度条的字符串，或每次刷新时返回字符串的无参函数。
        """
        self.set_extra(obj)
