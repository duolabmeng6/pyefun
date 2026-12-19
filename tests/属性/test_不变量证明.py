"""用反证法检查数学模型。模型与 Python 行为之间的连接由同目录的属性测试检查。"""

from z3 import And, Bool, If, Implies, Ints, Not, Or, Reals, Solver, sat, unsat


def 证明(前提, 结论):
    求解 = Solver()
    求解.set(timeout=5000)
    求解.add(前提)
    assert 求解.check() == sat, "前提必须有可行实例"
    求解.add(Not(结论))
    状态 = 求解.check()
    assert 状态 == unsat, 求解.model() if 状态 == sat else 求解.reason_unknown()


def test_等差序列端点给出全部成员的上下界():
    """range 中最后一个有效下标记作 n。任取成员 i，两种步长方向均成立。"""
    起点, 步长, i, n = Ints("start step i n")
    末项 = 起点 + n * 步长
    当前 = 起点 + i * 步长
    下界 = If(步长 > 0, 起点, 末项)
    上界 = If(步长 > 0, 末项, 起点)
    证明(And(步长 != 0, 0 <= i, i <= n), And(下界 <= 当前, 当前 <= 上界))


def test_取文本中间和删除的区间长度守恒():
    """按 Python 序列的单位步长、非负端点截断规则建模，包含负索引和超长数量。"""
    n, i, k = Ints("size start count")
    起点 = If(i < 0, If(n + i < 0, 0, n + i), i)
    左端 = If(起点 > n, n, 起点)
    右端 = If(k <= 0, 左端, If(起点 + k > n, n, 起点 + k))
    取出 = 右端 - 左端
    保留 = 左端 + (n - 右端)
    证明(
        n >= 0,
        And(
            取出 >= 0,
            取出 <= n,
            取出 <= If(k > 0, k, 0),
            保留 + 取出 == n,
            (取出 == 0) == Or(n == 0, k <= 0, i >= n),
        ),
    )


def test_标记前跳过的部分没有候选起点():
    """首个标记不晚于匹配中的标记。适用于任意正前缀上限，如邮箱 64 或 IPv4 首段 3。"""
    游标, p, 起点, 分隔, 上限 = Ints("cursor first_mark match_start matched_mark limit")
    证明(
        And(0 <= 游标, 游标 <= p, p <= 分隔, 游标 <= 起点, 分隔 - 起点 >= 1, 分隔 - 起点 <= 上限),
        起点 >= If(游标 > p - 上限, 游标, p - 上限),
    )


def test_时区换算保留整数秒():
    """假设时刻可表示，且反向使用同一瞬间的 UTC 偏移，包括夏令时重叠时段。"""
    秒, 偏移 = Ints("seconds offset")
    本地秒 = 秒 + 偏移
    天数 = 本地秒 / 86400
    日内秒 = 本地秒 % 86400
    证明(
        And(偏移 > -86400, 偏移 < 86400),
        And(日内秒 >= 0, 日内秒 < 86400, 天数 * 86400 + 日内秒 - 偏移 == 秒),
    )


def test_任务限额的基例与归纳步():
    """只考虑持锁状态变更。占用、归还、关闭或不变，完成事件与已投递任务配对。"""
    容量, 数量, 事件 = Ints("capacity pending event")
    已关闭 = Bool("closed")
    占用, 归还, 关闭 = 事件 == 1, 事件 == 2, 事件 == 3
    新数量 = 数量 + If(占用, 1, If(归还, -1, 0))
    新状态 = Or(已关闭, 关闭)

    def 有效(值):
        return And(值 >= 0, 值 <= 容量)

    证明(容量 > 0, 有效(0))
    证明(
        And(
            容量 > 0,
            有效(数量),
            Implies(占用, And(Not(已关闭), 数量 < 容量)),
            Implies(归还, 数量 > 0),
        ),
        And(有效(新数量), Implies(已关闭, And(新状态, 新数量 <= 数量))),
    )


def test_延时下界排除全库百倍加速():
    """对基线耗时低于等待时长百倍的一次正常返回，要求百倍提速将违反最短等待。"""
    指定, 基线, 优化后 = Reals("requested baseline elapsed")
    证明(And(指定 > 0, 基线 >= 指定, 基线 < 100 * 指定, 优化后 >= 指定), 100 * 优化后 > 基线)


def test_全半角表在各自像集上幂等且互为逆映射():
    """两个表逐码点翻译，各表的定义域之外都是恒等映射，枚举并集即可。"""
    from pyefun.核心支持库.文本操作 import _全角表, _半角表, 到全角, 到半角

    半角 = set(range(0x20, 0x7F))
    全角 = {0x3000, *range(0xFF01, 0xFF5F)}
    assert set(_全角表) == 半角 and set(_半角表) == 全角
    assert _半角表 == {值: 键 for 键, 值 in _全角表.items()}
    for 点 in 半角 | 全角:
        字 = chr(点)
        宽, 窄 = 到全角(字), 到半角(字)
        assert 到全角(宽) == 到全角(窄) == 宽
        assert 到半角(窄) == 到半角(宽) == 窄
        assert (宽 if 点 in 全角 else 窄) == 字
    # 在全部输入上，两种变换各自都把一对不同的字符变成同一字符。
    assert 到全角("!") == 到全角("！")
    assert 到半角("！") == 到半角("!")


def test_按月移动再返回仅在目标月容纳原日时可逆():
    """只移动整月，不含时区跳变。原月和目标月长度均视为给定的日历参数。"""
    年, 月, 日, 偏移, 原长度, 目标长度 = Ints("year month day offset source_days target_days")

    def 移动(y, m, d, 相差, 天数):
        序号 = m - 1 + 相差
        return y + 序号 / 12, 序号 % 12 + 1, If(d > 天数, 天数, d)

    新年, 新月, 新日 = 移动(年, 月, 日, 偏移, 目标长度)
    返回年, 返回月, 返回日 = 移动(新年, 新月, 新日, -偏移, 原长度)
    证明(
        And(
            年 >= 1,
            年 <= 9999,
            新年 >= 1,
            新年 <= 9999,
            月 >= 1,
            月 <= 12,
            日 >= 1,
            日 <= 原长度,
            原长度 >= 28,
            原长度 <= 31,
            目标长度 >= 28,
            目标长度 <= 31,
        ),
        And(
            新月 >= 1,
            新月 <= 12,
            新日 >= 1,
            新日 <= 目标长度,
            12 * (新年 - 年) + 新月 - 月 == 偏移,
            返回年 == 年,
            返回月 == 月,
            (返回日 == 日) == (日 <= 目标长度),
        ),
    )


def test_完整公历周期的日序和月周次():
    """400 年为 146097 天，恰好 20871 周。以星期一开头的月历行号为月周次。"""
    from calendar import Calendar

    from pyefun.核心支持库._日历 import _时刻

    月历 = Calendar(firstweekday=0)
    总天数 = 0
    for 年 in range(2000, 2400):
        日序 = 0
        for 月 in range(1, 13):
            周表 = 月历.monthdayscalendar(年, 月)
            月长 = max(map(max, 周表))
            for 周次, 一周 in enumerate(周表, 1):
                for 日 in 一周:
                    if 日:
                        日序 += 1
                        时间 = _时刻(年, 月, 日)
                        assert 时间.day_of_year == 日序
                        assert 时间.week_of_month == 周次
                        assert 时间.days_in_month == 月长
        总天数 += 日序
    assert 总天数 == 146097 == 20871 * 7


def test_网址前的空格不能位于协议名内部():
    """首个斜杠不晚于协议名后的斜杠。所找到的空格必须位于匹配起点之前。"""
    游标, 空格, 首斜杠, 起点, 斜杠 = Ints("cursor space first_slash start slash")
    证明(
        And(
            游标 >= 0,
            空格 >= -1,
            空格 < 首斜杠,
            首斜杠 <= 斜杠,
            起点 >= 游标,
            斜杠 >= 起点 + 2,
            Or(空格 < 起点, 空格 > 斜杠),
        ),
        起点 >= If(游标 > 空格 + 1, 游标, 空格 + 1),
    )


def test_逐段穷举IPv4地址十进制写法():
    """逐个位置检查 1 到 3 位的所有 ASCII 数字串，含前导零。合法写法恰有 256 种。"""
    from ipaddress import IPv4Address

    from pyefun import 正则匹配IP地址

    for i in range(4):
        四段 = ["127", "0", "0", "1"]
        合法 = set()
        for 宽度 in (1, 2, 3):
            for 数 in range(10**宽度):
                四段[i] = f"{数:0{宽度}d}"
                地址 = ".".join(四段)
                try:
                    IPv4Address(地址)
                except ValueError:
                    assert 正则匹配IP地址(地址) is None
                else:
                    assert 正则匹配IP地址(地址) is 地址
                    合法.add(四段[i])
        assert 合法 == set(map(str, range(256)))


def test_无反斜杠时转义还原在所有码点上恒等():
    """ASCII 原样通过，其他码点各产生一段完整的定长转义，不会跨界吞掉后续十六进制数字。"""
    from pyefun import 编码_USC2到ANSI

    # 按块枚举，包含独立的代理码点和非 BMP 字符。
    for 开始 in range(0, 0x110000, 4096):
        原文 = "".join(map(chr, range(开始, 开始 + 4096))).replace("\\", "")
        旧结果 = 原文.encode("ascii", "backslashreplace").decode("unicode_escape")
        assert 编码_USC2到ANSI(原文) == 旧结果 == 原文
    assert 编码_USC2到ANSI(r"\u4e2d") == "中"


def test_ASCII筛选在全部单字符上符合原规则():
    """逐码点筛选保持顺序，非空片段通过拼接组合，空结果用 None 表示。"""
    import string

    from pyefun import 文本区分_只取字母, 文本区分_只取数字

    for 码点 in range(128):
        字 = chr(码点)
        assert 文本区分_只取数字(字) == (字 if 字 in string.digits else None)
        for 类型, 字表 in enumerate(
            (string.ascii_letters, string.ascii_uppercase, string.ascii_lowercase)
        ):
            assert 文本区分_只取字母(字, 类型) == (字 if 字 in 字表 else None)
