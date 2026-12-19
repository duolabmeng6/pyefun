"""在标准库 datetime 上计算有向间隔和中英文相对时间。"""

from calendar import monthrange
from datetime import datetime, timedelta


def _月内钟面(时间: datetime, 跨时区: bool) -> tuple[int, int, int]:
    """同一时区直接比较当地时间，跨时区先消去两端的时分偏移。"""
    if not 跨时区:
        return 时间.day, 时间.hour, 时间.minute
    偏移 = (时间.utcoffset() or timedelta()).total_seconds()
    整时 = int(偏移 / 3600)
    分 = 时间.minute - (int(偏移 / 60) - 整时 * 60)
    # 旧版只在超出 60 分或 24 点时进位，恰好到达边界时保留原单位。
    进时 = (分 > 60) - (分 < 0)
    时 = 时间.hour - 整时 + 进时
    进日 = (时 > 24) - (时 < 0)
    return 时间.day + 进日, 时 - 24 * 进日, 分 - 60 * 进时


def _日历分量(起点: datetime, 终点: datetime) -> tuple[int, int, int, int, int]:
    """从小单位逐级借位，返回整月数与剩余的日、时、分、秒。"""
    跨时区 = 起点.tzinfo != 终点.tzinfo
    起日, 起时, 起分 = _月内钟面(起点, 跨时区)
    终日, 终时, 终分 = _月内钟面(终点, 跨时区)
    秒 = 终点.second - 起点.second - (终点.microsecond < 起点.microsecond)
    分 = 终分 - 起分 - (秒 < 0)
    时 = 终时 - 起时 - (分 < 0)
    日 = 终日 - 起日 - (时 < 0)
    月 = (终点.year - 起点.year) * 12 + 终点.month - 起点.month
    if 日 < 0:
        上月天数 = monthrange(终点.year, 终点.month - 1 or 12)[1]
        # 保留旧版在短月的进位规则。例如 1 月 31 日到 2 月末计一个月。
        if 日 + 上月天数 == monthrange(终点.year, 终点.month)[1]:
            日 = 0
        else:
            月 -= 1
            日 += max(上月天数, 起日)
    if 月 < 0:
        # 跨时区后两个时间的本地月份顺序可能与实际先后相反。
        return 0, 0, 0, 0, 秒 % 60
    return 月, abs(日), 时 + 24 * (时 < 0), 分 + 60 * (分 < 0), 秒 % 60


def _间隔(start: datetime, end: datetime) -> dict[str, int]:
    """年、月和日、周分别按日历计数，时、分、秒按实际时长向零截断。"""
    起点, 终点 = (end, start) if end < start else (start, end)
    月数 = _日历分量(起点, 终点)[0]
    天数 = end.toordinal() - start.toordinal()
    时长 = end - start
    if start.tzinfo is end.tzinfo and start.tzinfo is not None:
        # 同一时区的 datetime 比较和相减会忽略 fold，必须补回夏令时偏移再定方向。
        时长 += (start.utcoffset() or timedelta()) - (end.utcoffset() or timedelta())
    方向 = -1 if 时长 < timedelta() else 1
    秒数 = abs(时长) // timedelta(seconds=1)
    return {
        "years": 方向 * (月数 // 12),
        "months": 方向 * 月数,
        "days": 天数,
        "hours": 方向 * (秒数 // 3600),
        "minutes": 方向 * (秒数 // 60),
        "seconds": 方向 * 秒数,
        "weeks": int(天数 / 7),
    }


def _友好时间(时间: datetime, 当前: datetime, 语言: str) -> str:
    """以最大单位描述相对于当前的时间，沿用旧版各级进位阈值。"""
    将来 = 时间 > 当前
    总月, 日, 时, 分, 秒 = _日历分量(当前, 时间) if 将来 else _日历分量(时间, 当前)
    年, 月 = divmod(总月, 12)
    周, 余日 = divmod(日, 7)
    if 年 or (月 == 11 and 日 >= 16):
        数量, 中文, 英文 = 年 + (月 >= 7), "年", "year"
    elif 月:
        数量, 中文, 英文 = 月 + (日 >= 27), "个月", "month"
    elif 周:
        数量, 中文, 英文 = 周 + (余日 >= 4), "周", "week"
    elif 日:
        数量, 中文, 英文 = 日 + (时 >= 22), "天", "day"
    elif 时:
        数量, 中文, 英文 = 时, "小时", "hour"
    elif 分:
        数量, 中文, 英文 = 分, "分钟", "minute"
    else:
        数量, 中文, 英文 = max(1, 秒), "秒钟", "second"

    if 语言 == "zh":
        return f"{数量}{中文}" + ("后" if 将来 else "前")
    if 英文 == "second" and 数量 <= 10:
        描述 = "a few seconds"
    else:
        描述 = f"{数量} {英文}" + ("s" if 数量 > 1 else "")
    return f"in {描述}" if 将来 else f"{描述} ago"
