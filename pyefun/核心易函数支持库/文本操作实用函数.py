"""按分隔符截取、提取常见格式、生成样例数据和转换拼音。"""

import random
import re
import string
from collections.abc import Iterable

from .正则表达式实用函数 import 正则匹配IP地址, _基本区汉字

_部分汉字 = (
    "的一是了我不人在他有这个上们来到时大地为子中你说生国年着就那和要她出也得里后自以会家可下而过"
    "天去能对小多然于心学么之都好看起发当没成只如事把还用第样道想作种开美总从无情己面最女但现前些"
    "所同日手又行意动方期它头经长儿回位分爱老因很给名法间斯知世什两次使身者被高已亲其进此话常与活"
    "正感见明问力理尔点文几定本公特做外孩相西果走将月十实向声车全信重三机工物气每并别真打太新比才"
    "便夫再书部水像眼等体却加电主界门利海受听表德少克代员许稜先口由死安写性马光白或住难望教命花结"
    "乐色更拉东神记处让母父应直字场平报友关放至张认接告入笑内英军候民岁往何度山觉路带万男边风解叫"
    "任金快原吃妈变通师立象数四失满战远格士音轻目条呢病始达深完今提求清王化空业思切怎非找片罗钱紶"
    "吗语元喜曾离飞科言干流欢约各即指合反题必该论交终林请医晚制球决窢传画保读运及则房早院量苦火布"
    "品近坐产答星精视五连司巴奇管类未朋且婚台夜青北队久乎越观落尽形影红爸百令周吧识步希亚术留市半"
    "热送兴造谈容极随演收首根讲整式取照办强石古华諣拿计您装似足双妻尼转诉米称丽客南领节衣站黑刻统"
    "断福城故历惊脸选包紧争另建维绝树系伤示愿持千史谁准联妇纪基买志静阿诗独复痛消社算义竟确酒需单"
    "治卡幸兰念举仅钟怕共毛句息功官待究跟穿室易游程号居考突皮哪费倒价图具刚脑永歌响商礼细专黄块脚"
    "味灵改据般破引食仍存众注笔甚某沉血备习校默务土微娘须试怀料调广蜖苏显赛查密议底列富梦错座参八"
    "除跑亮假印设线温虽掉京初养香停际致阳纸李纳验助激够严证帝饭忘趣支春集丈木研班普导顿睡展跳获艺"
    "六波察群皇段急庭创区奥器谢弟店否害草排背止组州朝封睛板角况曲馆育忙质河续哥呼若推境遇雨标姐充"
    "围案伦护冷警贝著雪索剧啊船险烟依斗值帮汉慢佛肯闻唱沙局伯族低玩资屋击速顾泪洲团圣旁堂兵七露园"
    "牛哭旅街劳型烈姑陈莫鱼异抱宝权鲁简态级票怪寻杀律胜份汽右洋范床舞秘午登楼贵吸责例追较职属渐左"
    "录丝牙党继托赶章智冲叶胡吉卖坚喝肉遗救修松临藏担戏善卫药悲敢靠伊村戴词森耳差短祖云规窗散迷油"
    "旧适乡架恩投弹铁博雷府压超负勒杂醒洗采毫嘴毕九冰既状乱景席珍童顶派素脱农疑练野按犯拍征坏骨余"
    "承置臓彩灯巨琴免环姆暗换技翻束增忍餐洛塞缺忆判欧层付阵玛批岛项狗休懂武革良恶恋委拥娜妙探呀营"
    "退摇弄桌熟诺宣银势奖宫忽套康供优课鸟喊降夏困刘罪亡鞋健模败伴守挥鲜财孤枪禁恐伙杰迹妹藸遍盖副"
    "坦牌江顺秋萨菜划授归浪听凡预奶雄升碃编典袋莱含盛济蒙棋端腿招释介烧误乾坤"
)
_百家姓 = (
    "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜戚谢邹喻柏水窦章云苏潘葛奚范"
    "彭郎鲁韦昌马苗凤花方俞任袁柳酆鲍史唐费廉岑薛雷贺倪汤滕殷罗毕郝邬安常乐于时傅皮卞齐康伍余元卜"
    "顾孟平黄和穆萧尹姚邵湛汪祁毛禹狄米贝明臧计伏成戴谈宋茅庞熊纪舒屈项祝董梁杜阮蓝闵席季麻强贾路"
    "娄危江童颜郭梅盛林刁钟徐邱骆高夏蔡田樊胡凌霍虞万支柯昝管卢莫柯房裘缪干解应宗丁宣贲邓郁单杭洪"
    "包诸左石崔吉钮龚程嵇邢滑裴陆荣翁荀羊于惠甄曲家封芮羿储靳汲邴糜松井段富巫乌焦巴弓牧隗山谷车侯"
    "宓蓬全郗班仰秋仲伊宫宁仇栾暴甘钭历戎祖武符刘景詹束龙叶幸司韶郜黎蓟溥印宿白怀蒲邰从鄂索咸籍赖"
    "卓蔺屠蒙池乔阳郁胥能苍双闻莘党翟谭贡劳逄姬申扶堵冉宰郦雍却璩桑桂濮牛寿通边扈燕冀浦尚农温别庄"
    "晏柴瞿阎充慕连茹习宦艾鱼容向古易慎戈廖庾终暨居衡步都耿满弘匡国文寇广禄阙东欧殳沃利蔚越夔隆师"
    "巩厍聂晁勾敖融冷訾辛阚那简饶空曾毋沙乜养鞠须丰巢关蒯相查后荆红游竺权逮盍益桓公"
)
_常见百家姓 = (
    "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜戚谢邹喻柏水窦章云苏潘葛范彭"
    "郎鲁韦昌马苗凤花方俞任袁柳史唐费薛雷贺罗毕于齐萧尹姚顾孟平黄宋庞项祝董梁杜阮刘万丁石洪白田夏"
)
_手机前缀 = (
    "130",
    "131",
    "132",
    "134",
    "135",
    "136",
    "137",
    "138",
    "139",
    "147",
    "150",
    "151",
    "152",
    "153",
    "155",
    "156",
    "157",
    "158",
    "159",
    "170",
    "171",
    "180",
    "182",
    "183",
    "185",
    "186",
    "187",
    "188",
    "189",
)
_邮箱域名 = (
    "qq.com",
    "sina.com",
    "126.com",
    "163.com",
    "hotmail.com",
    "139.com",
    "189.com",
    "sohu.com",
    "21cn.com",
    "tom.com",
    "aol.com",
    "263.com",
    "aliyun.com",
    "foxmail.com",
    "yeah.net",
)
_英文字母 = {0: re.compile(r"[a-zA-Z]+"), 1: re.compile(r"[A-Z]+"), 2: re.compile(r"[a-z]+")}
_十进制数字 = re.compile(r"\d+")
# 从同一组正则派生 ASCII 删除表。非 ASCII 文本仍按原表达式识别各语言的十进制数字。
_筛选表 = {
    格式: tuple(i if 格式.fullmatch(chr(i)) else None for i in range(128))
    for 格式 in (*_英文字母.values(), _十进制数字)
}
_邮箱格式 = re.compile(r"[a-zA-Z0-9_.+-]{1,64}@[a-zA-Z0-9.-]+\.[a-zA-Z]{1,63}")
_网址格式 = re.compile(r"(?<![a-zA-Z0-9+.-])[a-zA-Z][a-zA-Z0-9+.-]*://\S+")
_地址格式 = re.compile(r"(?<![0-9.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9.])")
_端点格式 = re.compile(rf"{_地址格式.pattern}:[0-9]{{1,5}}(?!\d)")
# 先定位号段，便于正则引擎跳到 1。回看中的两位为已匹配的号段，仍排除前一个 Unicode 数字。
_手机格式 = re.compile(r"1[3-9](?<!\d..)[0-9]{9}(?!\d)")


def strCut(内容: str, 表达式: str) -> str:
    """按“左边界$右边界”截取文本。没有 $ 时取左边界之后，多个 $ 时返回原文。"""
    左边, _, 右边 = 表达式.partition("$")
    if "$" in 右边:
        return 内容
    return 文本_取出中间文本(内容, 左边, 右边)


def 文本_取左边(需取文本: str, 欲寻找的文本: str) -> str:
    """取首个分隔符之前的文本，未找到时返回空串。"""
    return 文本_取出中间文本(需取文本, "", 欲寻找的文本)


def 文本_取右边(需取文本: str, 欲寻找的文本: str) -> str:
    """取首个分隔符之后的文本，未找到时返回空串。"""
    return 文本_取出中间文本(需取文本, 欲寻找的文本, "")


def 文本_取出中间文本(需取文本: str, 左边文本: str, 右边文本: str) -> str:
    """返回第一对边界之间的文本。空边界表示开头或结尾，找不到指定边界时返回空串。"""
    开始 = 需取文本.find(左边文本) if 左边文本 else 0
    if 开始 == -1:
        return ""
    开始 += len(左边文本)
    结束 = 需取文本.find(右边文本, 开始) if 右边文本 else len(需取文本)
    return "" if 结束 == -1 else 需取文本[开始:结束]


def _随机文本(字符集: str, 数量: int) -> str:
    return "".join(random.choices(字符集, k=max(1, 数量)))


def 文本_取随机字母(取出的数量: int, 类型: int = 2) -> str:
    """产生随机英文字母。类型 0 为小写，1 为大写，2 为混合，至少取一个。"""
    字符集 = {0: string.ascii_lowercase, 1: string.ascii_uppercase, 2: string.ascii_letters}
    return _随机文本(字符集.get(类型, string.ascii_lowercase), 取出的数量)


def 文本_取随机字母和数字(取出的数量: int) -> str:
    """从英文字母和数字中随机选择，至少取一个字符。"""
    return _随机文本(string.ascii_letters + string.digits, 取出的数量)


def 文本_取随机数字(取出的数量: int) -> str:
    """生成至少一位的随机数字串，可能以零开头。"""
    return _随机文本(string.digits, 取出的数量)


def 文本_取随机汉字(取出的数量: int) -> str:
    """从内置字表随机选择汉字，至少取一个。"""
    return _随机文本(_部分汉字, 取出的数量)


def 文本_取随机姓氏(取常见姓氏: bool = False) -> str:
    """随机返回一个单字姓氏，可限制在常见姓氏中。"""
    return random.choice(_常见百家姓 if 取常见姓氏 else _百家姓)


def 文本_取随机手机号() -> str:
    """按常用号段生成 11 位示例手机号，号码可能真实存在。"""
    return random.choice(_手机前缀) + 文本_取随机数字(8)


def 文本_取随机邮箱() -> str:
    """按常用邮箱域名生成示例地址，地址可能真实存在。"""
    用户名 = _随机文本(string.ascii_lowercase + string.digits, random.randint(6, 12))
    return f"{用户名}@{random.choice(_邮箱域名)}"


def 文本_删左边(欲处理文本: str, 删除长度: int) -> str:
    """从左侧删除指定数量的字符，长度非正时保留原文。"""
    return 欲处理文本[删除长度 if 删除长度 > 0 else 0 :]


def 文本_删右边(欲处理文本: str, 删除长度: int) -> str:
    """从右侧删除指定数量的字符，长度非正时保留原文。"""
    return 欲处理文本[:-删除长度] if 删除长度 > 0 else 欲处理文本


def 文本_删中间(欲处理文本: str, 起始位置: int, 删除长度: int) -> str:
    """从零基索引开始删除指定数量的字符，负索引从末尾算起。"""
    if 删除长度 <= 0:
        return 欲处理文本[:]
    if 起始位置 < 0:
        起始位置 = max(0, len(欲处理文本) + 起始位置)
    return 欲处理文本[:起始位置] + 欲处理文本[起始位置 + 删除长度 :]


def 文本_取出文本中汉字(欲处理文本: str) -> str:
    """按原顺序拼接 Unicode 基本区汉字。"""
    return "" if str.isascii(欲处理文本) else "".join(_基本区汉字.findall(欲处理文本))


def 文本_逐字分割(欲处理文本: str) -> list[str]:
    """按 Unicode 码点将文本拆为列表。"""
    return list(欲处理文本)


def 文本_颠倒(欲处理文本: str) -> str:
    """按 Unicode 码点逆序排列文本。"""
    return 欲处理文本[::-1]


def 文本_是否为汉字(欲处理文本: str) -> bool:
    """判断非空文本是否全由基本区汉字组成。"""
    return _基本区汉字.fullmatch(欲处理文本) is not None


def 文本区分_只取字母(欲处理文本: str, type: int = 0) -> str | None:
    """提取英文字母。

    Args:
        欲处理文本: 源文本。
        type: 0 提取全部，1 仅大写，2 仅小写。

    Returns:
        按原顺序拼接的字母，未匹配时返回 None。

    Raises:
        ValueError: 类型不在 0 至 2 之间。
    """
    格式 = _英文字母.get(type)
    if 格式 is None:
        raise ValueError("type 应为 0、1 或 2")
    return _按字符筛选(欲处理文本, 格式)


def 文本区分_只取数字(欲处理文本: str) -> str | None:
    """按原顺序拼接十进制数字，未匹配时返回 None。"""
    return _按字符筛选(欲处理文本, _十进制数字)


def _按字符筛选(原文: str, 格式: re.Pattern[str]) -> str | None:
    if str.isascii(原文):
        return str.translate(原文, _筛选表[格式]) or None
    return "".join(格式.findall(原文)) or None


def 判断文本(文本: str, 关键字: str | Iterable[str]) -> bool:
    """判断文本是否包含任一关键字，字符串参数视作单个关键字。"""
    if isinstance(关键字, str):
        return 关键字 in 文本
    return any(词 in 文本 for 词 in 关键字)


def 判断文本s(文本: str, 关键字: str | Iterable[str]) -> str:
    """按给定顺序返回首个命中的关键字，无匹配时返回空串。"""
    if isinstance(关键字, str):
        return 关键字 if 关键字 in 文本 else ""
    return next((词 for 词 in 关键字 if 词 in 文本), "")


def 文本_取手机号码(欲处理文本: str) -> list[str] | None:
    """提取完整的 11 位大陆手机号，无匹配时返回 None。"""
    return _手机格式.findall(欲处理文本) or None


def 文本_取IP地址(欲处理文本: str) -> list[str] | None:
    """提取合法的点分十进制 IPv4 地址，无匹配时返回 None。"""
    return [
        地址 for 地址 in _按标记查找(欲处理文本, _地址格式, ".", 3) if 正则匹配IP地址(地址)
    ] or None


def 文本_取电话号码(欲处理文本: str) -> list[str] | None:
    """提取带 3 至 4 位区号的固定电话号码，无匹配时返回 None。"""
    return re.findall(r"(?<!\d)[0-9]{3,4}[\s-]?[0-9]{7,8}(?!\d)", 欲处理文本) or None


def 文本_取QQ号码(欲处理文本: str) -> list[str] | None:
    """提取首位非零的 5 至 11 位 QQ 号，无匹配时返回 None。"""
    return re.findall(r"(?<!\d)[1-9][0-9]{4,10}(?!\d)", 欲处理文本) or None


def 文本_取邮政编码(欲处理文本: str) -> list[str] | None:
    """提取独立的六位邮政编码，无匹配时返回 None。"""
    return re.findall(r"(?<!\d)[0-9]{6}(?!\d)", 欲处理文本) or None


def 文本_取身份证号码(欲处理文本: str) -> list[str] | None:
    """兼容提取 15 至 18 位身份证候选串，不校验日期及校验位，未找到返回 None。"""
    return re.findall(r"(?<!\d)[1-9][0-9]{13,16}[0-9Xx](?![0-9Xx])", 欲处理文本) or None


def 文本_取双字节字符(欲处理文本: str) -> str:
    """沿用旧名，提取码点大于 255 的字符，与具体字节编码无关。"""
    if str.isascii(欲处理文本):
        return ""
    return "".join(re.findall(r"[^\x00-\xff]+", 欲处理文本))


def 文本_取网址(欲处理文本: str) -> list[str] | None:
    """提取带协议的网址，遇到空白结束，无匹配时返回 None。"""
    if type(欲处理文本) is str and ":" not in 欲处理文本:
        return None
    return _按标记查找(欲处理文本, _网址格式, "/", None) or None


def 文本_取IP跟端口(欲处理文本: str) -> list[str] | None:
    """提取 IPv4 地址和 0 至 65535 的端口，无匹配时返回 None。"""
    结果 = []
    for 项 in _按标记查找(欲处理文本, _端点格式, ".", 3):
        地址, _, 端口 = 项.partition(":")
        if 正则匹配IP地址(地址) and int(端口) <= 65535:
            结果.append(项)
    return 结果 or None


def 文本_取邮箱号码(欲处理文本: str) -> list[str] | None:
    """提取常见的 ASCII 邮箱地址，无匹配时返回 None。"""
    return _按标记查找(欲处理文本, _邮箱格式, "@", 64) or None


def _按标记查找(文本: str, 格式: re.Pattern[str], 标记: str, 前缀上限: int | None) -> list[str]:
    """IPv4 首段最多三位，邮箱用户名最多 64 位，网址协议名不限长度但不含空格。"""
    位置 = str.find(文本, 标记)
    if 位置 < 0:
        return []
    # 短文和密集记录直接批量查找。跳过首地址自身可能包含的其他点。
    if type(文本) is not str or len(文本) <= 256 or 文本.find(标记, 位置 + 12, 位置 + 256) >= 0:
        return 格式.findall(文本)
    结果 = []
    起点 = 0
    while 位置 >= 0:
        if 前缀上限 is None:
            # 协议名无法跨过空格。区间内找不到空格时仍从上一匹配的末尾开始。
            候选 = 文本.rfind(" ", 起点, 位置) + 1
        else:
            候选 = 位置 - 前缀上限
        匹配 = 格式.search(文本, max(起点, 候选))
        if not 匹配:
            break
        结果.append(匹配[0])
        起点 = 匹配.end()
        位置 = 文本.find(标记, 起点)
    return 结果


def 文本_大小写翻转(欲处理文本: str) -> str:
    """交换文本中字母的大小写。"""
    return 欲处理文本.swapcase()


def 文本_是否为大写字母(欲处理文本: str) -> bool:
    """判断是否含有区分大小写的字符且这些字符全为大写。"""
    return 欲处理文本.isupper()


def 文本_是否为小写字母(欲处理文本: str) -> bool:
    """判断是否含有区分大小写的字符且这些字符全为小写。"""
    return 欲处理文本.islower()


def 文本_是否为字母(欲处理文本: str) -> bool:
    """判断非空文本是否全为 Unicode 字母，包括汉字。"""
    return 欲处理文本.isalpha()


def 文本_是否为数字字母(欲处理文本: str) -> bool:
    """判断非空文本是否只含 Unicode 字母或数字。"""
    return 欲处理文本.isalnum()


def 文本_是否为数字(欲处理文本: str) -> bool:
    """按 str.isdigit 判断非空文本是否全由数字组成。"""
    return 欲处理文本.isdigit()


def 文本_取出现次数(
    欲处理文本: str, 欲查询的文本: str, 开始的位置: int = 0, 结束的位置: int = 0
) -> int:
    """统计不重叠子串的出现次数，结束位置非正时搜索到末尾。"""
    return 欲处理文本.count(欲查询的文本, 开始的位置, 结束的位置 if 结束的位置 > 0 else None)


def 文本_单词首字母大写(欲处理文本: str) -> str:
    """将每个单词的首字母转为大写，其余字母转为小写。"""
    return 欲处理文本.title()


def 文本_填充空格_居中(欲处理文本: str, 填充目标长度: int) -> str:
    """用半角空格补足宽度，使文本居中。"""
    return 欲处理文本.center(填充目标长度)


def 文本_填充空格_左对齐(欲处理文本: str, 填充目标长度: int) -> str:
    """在右侧补空格，使文本左对齐。"""
    return 欲处理文本.ljust(填充目标长度)


def 文本_填充空格_右对齐(欲处理文本: str, 填充目标长度: int) -> str:
    """在左侧补空格，使文本右对齐。"""
    return 欲处理文本.rjust(填充目标长度)


def 文本_自动补零(欲处理文本: str, 填充目标长度: int) -> str:
    """从左侧补零到目标宽度，正负号保留在首位。"""
    return 欲处理文本.zfill(填充目标长度)


def 数组_转文本(数组: Iterable[str], 分隔符: str = "\r\n") -> str:
    """用分隔符拼接字符串，默认使用 CRLF 换行。"""
    return 分隔符.join(数组)


def 文本_判断文本前缀(
    欲处理文本: str, 开头的文本: str | tuple[str, ...], 开始的位置: int = 0, 结束的位置: int = 0
) -> bool:
    """检查区间内的文本前缀，结束位置非正时取到末尾。"""
    return 欲处理文本.startswith(开头的文本, 开始的位置, 结束的位置 if 结束的位置 > 0 else None)


def 文本_判断文本后缀(
    欲处理文本: str, 结尾的文本: str | tuple[str, ...], 开始的位置: int = 0, 结束的位置: int = 0
) -> bool:
    """检查区间内的文本后缀，结束位置非正时取到末尾。"""
    return 欲处理文本.endswith(结尾的文本, 开始的位置, 结束的位置 if 结束的位置 > 0 else None)


def 文本_TAB转空格(欲处理文本: str, 转换的数量: int = 8) -> str:
    """按制表位宽度将制表符展开为空格，默认每 8 列对齐。"""
    if type(欲处理文本) is str and "\t" not in 欲处理文本:
        # 没有制表符也要按当前解释器的规则检查宽度，空串可避免再次扫描全文。
        "".expandtabs(tabsize=转换的数量)
        return 欲处理文本
    return 欲处理文本.expandtabs(tabsize=转换的数量)


def 文本_取随机IP() -> str:
    """生成四段取值均在 0 至 255 间的 IPv4 地址。"""
    return ".".join(str(random.randint(0, 255)) for _ in range(4))


def 文本_取中间_批量(欲处理文本: str, 前面的文本: str, 后面的文本: str) -> list[str]:
    """按顺序提取成对边界中的非空文本。任一边界为空时返回空列表。"""
    if not 前面的文本 or not 后面的文本:
        return []
    结果 = []
    位置 = 0
    while (左侧 := 欲处理文本.find(前面的文本, 位置)) != -1:
        内容开始 = 左侧 + len(前面的文本)
        右侧 = 欲处理文本.find(后面的文本, 内容开始)
        if 右侧 == -1:
            break
        if 右侧 > 内容开始:
            结果.append(欲处理文本[内容开始:右侧])
        位置 = 右侧 + len(后面的文本)
    return 结果


def 文本_汉字转拼音(
    欲处理文本: str,
    连接符: str = "",
    拼音风格: int = 0,
    遍历多音: bool = False,
    无拼音处理: int = 0,
    严格规范: bool = False,
) -> str:
    """使用 pypinyin 生成拼音。

    Args:
        欲处理文本: 要转换的中文文本。
        连接符: 相邻读音间的分隔符。
        拼音风格: 0 为全拼，1 带声调，2 仅声母，3 仅首字母。
        遍历多音: 是否保留同一字的多个读音。
        无拼音处理: 0 保留原文，1 忽略，2 转为十六进制码点。
        严格规范: 是否按严格拼音规范处理声母和韵母。

    Returns:
        按指定风格和连接符拼接的读音。

    Raises:
        ModuleNotFoundError: 尚未安装 pyefun[text] 中的 pypinyin。

    Examples:
        >>> 文本_汉字转拼音("中国", "-")
        'zhong-guo'
    """
    try:
        from pypinyin import Style, pinyin
    except ModuleNotFoundError as exc:
        if exc.name != "pypinyin":
            raise
        raise ModuleNotFoundError("汉字转拼音需要 pypinyin，请安装 pyefun[text]") from exc
    风格 = {0: Style.NORMAL, 1: Style.TONE, 2: Style.INITIALS, 3: Style.FIRST_LETTER}
    处理 = {0: "default", 1: "ignore", 2: "replace"}
    风格值 = 风格.get(拼音风格, Style.NORMAL)
    处理值 = 处理.get(无拼音处理, "default")
    # 纯 ASCII 按整段无拼音文本处理。保留上面的导入及参数检查，十六进制形式仍由原库处理。
    if (
        type(欲处理文本) is str
        and 欲处理文本.isascii()
        and type(连接符) is str
        and 处理值 != "replace"
    ):
        return 欲处理文本 if 处理值 == "default" else ""
    读音列表 = pinyin(
        hans=欲处理文本,
        style=风格值,
        heteronym=遍历多音,
        errors=处理值,
        strict=严格规范,
    )
    return 连接符.join(读音 for 一字多音 in 读音列表 for 读音 in 一字多音)
