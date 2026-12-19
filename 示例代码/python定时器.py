"""装饰器注册一次性任务，用时钟返回的对象取消周期任务。"""

from pyefun import 时钟, 时钟周期事件


def main() -> None:
    @时钟周期事件(时钟周期=100)
    def 定时任务() -> bool:
        print("单次任务")
        return False

    def 定时任务2() -> None:
        print("周期任务")

    任务 = 时钟(定时任务2, 时钟周期=200)

    @时钟周期事件(时钟周期=500)
    def 定时任务3() -> bool:
        任务.cancel()
        print("停止周期任务")
        return False

    任务.join()


if __name__ == "__main__":
    main()
