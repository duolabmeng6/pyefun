"""通过标准输入输出与受信任的命令交互。"""

import subprocess


class 终端类:
    """按运行、写入、关闭输入、读取结果的顺序调用，每次只运行一条命令。"""

    def __init__(self) -> None:
        self.s: subprocess.Popen[bytes] | None = None

    def 运行(self, 命令: str | list[str]) -> None:
        """启动命令。列表参数直接启动进程，字符串交给 shell，仅适用于可信输入。"""
        if self.s is not None and self.s.poll() is None:
            raise RuntimeError("请先结束当前命令")
        self.s = subprocess.Popen(
            命令, stdout=subprocess.PIPE, stdin=subprocess.PIPE, shell=isinstance(命令, str)
        )

    def 标准输入(self, 命令: bytes) -> None:
        """写入字节，不自动添加换行。"""
        if not self.s or not self.s.stdin:
            raise RuntimeError("请先运行命令")
        self.s.stdin.write(命令)

    def 关闭标准输入(self) -> None:
        """刷新并关闭输入管道。"""
        if self.s and self.s.stdin:
            self.s.stdin.close()

    def 取返回结果(self) -> str:
        """等待命令结束并按 UTF-8 解码全部标准输出。"""
        if not self.s or not self.s.stdout:
            raise RuntimeError("请先运行命令")
        self.关闭标准输入()
        with self.s:
            return self.s.stdout.read().decode()
