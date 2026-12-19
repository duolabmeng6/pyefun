"""用临时目录核验归档的内容、前缀选择和重复解压，与压缩算法实现无关。"""

import stat
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun.编码解码 import (
    gzip压缩,
    gzip解压,
    zip压缩,
    zip压缩2,
    zip解压,
    zip解压2,
    zlib压缩,
    zlib解压,
)

片段 = st.binary(max_size=128)
目录名 = st.sampled_from(["子目录", "子目录2", "多 个字", "目录a"])
文件记录 = st.lists(st.tuples(目录名, 片段), min_size=1, max_size=7)


def _文件树(根):
    """使用归档分隔符表示文件路径，空目录独立核对。"""
    return {
        文件.relative_to(根).as_posix(): 文件.read_bytes()
        for 文件 in 根.rglob("*")
        if 文件.is_file()
    }


def _清除单文件归档的UTF8标志(包):
    """仅处理本测试创建的单成员、无注释 ZIP，保留实际的 UTF-8 名称字节。"""
    数据 = bytearray(包.read_bytes())
    assert 数据[-22:-18] == b"PK\x05\x06"
    目录 = int.from_bytes(数据[-6:-2], "little")
    assert 数据[:4] == b"PK\x03\x04" and 数据[目录 : 目录 + 4] == b"PK\x01\x02"
    # 通用标志第 11 位在本地文件头和中央目录中各有一份。
    for 高字节 in (7, 目录 + 9):
        assert 数据[高字节] & 0x08
        数据[高字节] &= ~0x08
    包.write_bytes(数据)


@given(片段, 目录名, st.booleans(), st.sampled_from(["├⌐", "├▒", "├ƒ"]))
@example(b"first", "子目录", True, "├⌐")
@example(b"second", "子目录", False, "├⌐")
@settings(max_examples=25)
def test_仅对漏标的UTF8名称进行恢复并按原名前缀选择(内容, 目录, 漏标, 特殊名称):
    """dd2c4ad 恢复旧归档名称，99b86f6 先恢复再过滤，并避免二次解码。"""
    with TemporaryDirectory() as 临时:
        根 = Path(临时)
        包 = 根 / "示例.zip"
        # 已标记时，合法的“├⌐”若被强行按 CP437 重解码会变成“é”。
        名称 = f"{目录}/中文.txt" if 漏标 else f"files/{特殊名称}.txt"
        with ZipFile(包, "w") as 归档:
            归档.writestr(名称, 内容)
        if 漏标:
            _清除单文件归档的UTF8标志(包)
        with ZipFile(包) as 归档:
            assert 归档.namelist() == [名称.encode().decode("cp437") if 漏标 else 名称]

        for 编号, 前缀 in enumerate([[], [名称.split("/")[0] + "/"], ["未选中/"]]):
            目标 = 根 / str(编号)
            assert zip解压2(包, 目标, 前缀)
            assert _文件树(目标) == ({} if 编号 == 2 else {名称: 内容})


@given(片段, st.sampled_from(["w", "a", "x"]))
@example("原始内容".encode(), "w")
@settings(max_examples=25)
def test_原地压缩失败不会截断文件(内容, 模式):
    with TemporaryDirectory() as 临时:
        源 = Path(临时) / "源.bin"
        源.write_bytes(内容)
        assert zip压缩(源, 源, mode=模式) is False
        assert 源.read_bytes() == 内容
        assert zip压缩2(源, 源) is False
        assert 源.read_bytes() == 内容


@given(片段, st.lists(目录名, max_size=3), st.booleans())
@example(b"keep", [], False)
@example(b"keep", ["子目录", "目录a"], True)
@settings(max_examples=25)
def test_越界条目不改写解压目录外的哨兵(内容, 子目录, 先写有效条目):
    """越界条目和哨兵都限制在本轮临时目录内，不要求回滚先前解压的文件。"""
    with TemporaryDirectory() as 临时:
        根 = Path(临时)
        包 = 根 / "示例.zip"
        哨兵 = 根 / "保留"
        哨兵.write_bytes(内容)
        with ZipFile(包, "w") as 归档:
            if 先写有效条目:
                归档.writestr("合法/文件", "示例")
            名称 = "/".join([*子目录, *([".."] * (len(子目录) + 1)), 哨兵.name])
            归档.writestr(名称, 内容 + b"!")
        for 解压 in (zip解压, zip解压2):
            目标 = 根 / 解压.__name__
            目标.joinpath(*子目录).mkdir(parents=True, exist_ok=True)
            assert 解压(包, 目标) is False
            assert 哨兵.read_bytes() == 内容


@given(st.lists(目录名, max_size=3), st.booleans())
@settings(max_examples=20)
def test_仅允许恢复指向解压目录内的链接(子目录, 越界):
    """只记录创建链接的意图，Windows 同样无需链接权限。"""
    with TemporaryDirectory() as 临时:
        根 = Path(临时)
        包 = 根 / "示例.zip"
        信息 = ZipInfo("/".join([*子目录, "引用"]))
        信息.create_system = 3
        信息.external_attr = (stat.S_IFLNK | 0o777) << 16
        引用 = "../" * (len(子目录) + int(越界)) + "data.txt"
        with ZipFile(包, "w") as 归档:
            归档.writestr(信息, 引用)
        with patch.object(Path, "symlink_to", autospec=True) as 创建链接:
            assert zip解压2(包, 根 / "目标") is (not 越界)
            if 越界:
                创建链接.assert_not_called()
            else:
                # 解压器先解析根路径。macOS 临时目录可能经符号链接，Windows 可能使用短路径。
                创建链接.assert_called_once_with(
                    (根 / "目标").resolve().joinpath(*子目录, "引用"), 引用
                )


@given(文件记录, st.sets(目录名, max_size=3))
@example([("子目录", b""), ("子目录2", b"x")], {"子目录"})
@settings(max_examples=25)
def test_ZIP过滤后分组解压等于一次全部解压(记录, 选中):
    """选择目录前缀不混入同名开头的兄弟目录，压缩包自身不被打包。"""
    with TemporaryDirectory() as 临时:
        根 = Path(临时)
        源 = 根 / "源"
        (源 / "空").mkdir(parents=True)
        for 编号, (目录, 数据) in enumerate(记录):
            (源 / 目录).mkdir(exist_ok=True)
            (源 / 目录 / f"文件{编号}.bin").write_bytes(数据)
        包 = 源 / "结果.zip"
        预期 = {"源/" + 名称: 数据 for 名称, 数据 in _文件树(源).items()}
        for 压缩 in (zip压缩, zip压缩2):
            assert 压缩(包, 源)
            with ZipFile(包) as 归档:
                assert {名: 归档.read(名) for 名 in 归档.namelist() if not 名.endswith("/")} == 预期
        目标 = 根 / "分组"
        前缀 = ["源/空/", *(f"源/{目录}/" for 目录 in sorted(选中))]
        assert zip解压2(包, 目标, 前缀)
        assert (目标 / "源/空").is_dir()
        assert _文件树(目标) == {名: 值 for 名, 值 in 预期.items() if 名.split("/")[1] in 选中}
        余下 = {目录 for 目录, _ in 记录} - 选中
        if 余下:
            assert zip解压2(包, 目标, [f"源/{目录}/" for 目录 in sorted(余下)])
        assert _文件树(目标) == 预期
        assert zip解压(包, 根 / "全部") is None
        assert _文件树(根 / "全部") == 预期
        assert zip解压2(包, 目标)
        assert _文件树(目标) == 预期


@given(st.lists(片段, min_size=1, max_size=5))
@settings(max_examples=25)
def test_追加归档保持已有条目和写入顺序(内容):
    with TemporaryDirectory() as 临时:
        根 = Path(临时)
        包 = 根 / "结果.zip"
        for 序号, 数据 in enumerate(内容):
            源 = 根 / f"资料{序号}.txt"
            源.write_bytes(数据)
            assert zip压缩(包, 源, mode="a" if 序号 else "x")
            with ZipFile(包) as 归档:
                assert 归档.namelist() == [f"资料{i}.txt" for i in range(序号 + 1)]
                assert [归档.read(条目) for 条目 in 归档.namelist()] == 内容[: 序号 + 1]


@given(st.lists(片段, min_size=1, max_size=6), st.integers(0, 9))
def test_gzip多成员流与整体压缩还原相同内容(分片, 级别):
    数据 = b"".join(分片)
    对照 = zlib解压(zlib压缩(数据))
    成员流 = b"".join(gzip压缩(块, 级别) for 块 in 分片)
    assert gzip解压(成员流) == gzip解压(gzip压缩(数据, 级别)) == 对照 == 数据
