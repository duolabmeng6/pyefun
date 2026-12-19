"""使用 ubelt 在终端显示迭代进度。"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import ubelt as ub


def 调试输出(obj: Any) -> None:
    """使用 ubelt 格式化对象并输出。"""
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
        """将已完成计数增加指定步数。"""
        self.step(inc=步数, force=强制显示)

    def 完成(self, 步数: int = 1, 强制显示: bool = False) -> None:
        """结束显示，保留旧参数但不增加计数。"""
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
        """在进度条外另起一行显示对象。"""
        self.ensure_newline()
        print(obj)

    def 附加输出(self, obj: Any) -> None:
        """设置附加文本或生成该文本的无参函数。"""
        self.set_extra(obj)
