"""文件存储共用约定，以临时目录覆盖正常写入、失败和根目录边界。"""

import inspect
import os
import shutil
import stat
from contextlib import contextmanager, nullcontext
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from pyefun import efcFile, 文件存储
from pyefun.文件存储 import FileStorageInterface, 文件存储管理器, 本地文件存储


def test_efcFile的六个类可使用原位置参数与英文关键字():
    """以 duolabmeng6/efcFile 的 35f56b0 为准，离线核对 54 个操作、5 个构造和 3 个管理方法。"""

    def 兼容(入口, *名称, 默认值=()):
        签名 = inspect.signature(入口)
        assert tuple(签名.parameters)[: len(名称)] == 名称
        签名.bind(*名称)
        签名.bind(**dict.fromkeys(名称))
        if 默认值:
            签名.bind(*名称[: -len(默认值)])
            assert tuple(签名.parameters[k].default for k in 名称[-len(默认值) :]) == 默认值

    构造 = {
        "FileStorageManager": ("default_storage", ()),
        "LocalFileStorage": ("storage_path", ("./storage/",)),
        "OSSFileStorage": ("access_key secret_key endpoint bucket_name path_prefix", ("",)),
        "S3FileStorage": (
            "access_key secret_key endpoint_url region_name bucket_name path_prefix",
            ("auto", "", ""),
        ),
        "QiniuFileStorage": ("access_key secret_key bucket_name domain path_prefix", ("",)),
    }
    for 名称 in ("FileStorageInterface", *构造):
        assert 名称 in efcFile.__all__ and 名称 in 文件存储.__all__
        类 = getattr(efcFile, 名称)
        assert 类 is getattr(文件存储, 名称)
        if 名称 in 构造:
            参数, 默认值 = 构造[名称]
            兼容(类, *参数.split(), 默认值=默认值)
        兼容(类.put, "self", "key", "data")
        for 方法 in (类.copy, 类.move):
            兼容(方法, "self", "key", "to_key")
        for 方法 in (类.get, 类.delete, 类.exists, 类.size, 类.list, 类.mime_type):
            兼容(方法, "self", "key")
        assert inspect.signature(类.list).return_annotation == list[str]
    管理 = efcFile.FileStorageManager
    兼容(管理.set_storage, "self", "storage_name", "storage")
    兼容(管理.disk, "self", "storage_name")
    兼容(管理.get_disk, "self")


def test_按本地路径上传和从当前位置写入二进制流(tmp_path):
    盘 = 本地文件存储(tmp_path / "库")
    管理 = 文件存储管理器().注册("local", 盘)
    源 = tmp_path / "会议.wav"
    源.write_bytes(b"wave" * 200000)
    assert 管理.上传文件(本地路径=源, 目标路径="录音/会议.wav")
    assert 盘.读取("录音/会议.wav") == 源.read_bytes()
    with 源.open("rb") as 流:
        流.seek(10)
        assert 盘.put(key="部分", data=流)
        assert not 流.closed
    assert 盘.读取("部分") == 源.read_bytes()[10:]
    with pytest.raises(FileNotFoundError):
        盘.上传文件(tmp_path / "缺少", "部分")
    with pytest.raises(TypeError):
        盘.写入("部分", StringIO("text"))
    assert 盘.读取("部分") == 源.read_bytes()[10:]


def test_只读盘按路径下载并保护已有文件(tmp_path, monkeypatch):
    根 = tmp_path / "库"
    本地文件存储(根).写入("录音/会议.wav", b"wave" * 600000)
    只读盘 = 本地文件存储(根, 只读=True)
    管理 = 文件存储管理器().注册("local", 只读盘)
    monkeypatch.chdir(tmp_path)
    目标 = tmp_path / "会议.wav"
    assert 管理.下载文件(路径="录音/会议.wav", 保存地址="会议.wav") == 目标
    assert 目标.read_bytes() == b"wave" * 600000
    本地文件存储(根).写入("空", b"")
    with pytest.raises(FileExistsError):
        只读盘.下载文件("空", 目标)
    with pytest.raises(TypeError):
        只读盘.下载文件("空", 目标, 覆盖="False")
    with pytest.raises(FileNotFoundError):
        管理.下载文件("缺失", 目标, 覆盖=True)
    assert 目标.read_bytes() == b"wave" * 600000
    assert 管理.下载文件("空", 目标, 覆盖=True) == 目标
    assert 目标.read_bytes() == b""
    with pytest.raises(FileNotFoundError):
        只读盘.下载文件("空", tmp_path / "缺失" / "文件")
    with pytest.raises(IsADirectoryError):
        只读盘.下载文件("空", tmp_path, 覆盖=True)
    assert set(tmp_path.iterdir()) == {根, 目标}


def test_本地盘不生成临时链接(tmp_path):
    盘 = 本地文件存储(tmp_path)
    with pytest.raises(NotImplementedError):
        盘.取临时链接("a")
    assert not list(tmp_path.iterdir())


def test_管理器兼容只提供旧版英文操作的外部盘(tmp_path):
    class 旧盘:
        def get(self, key):
            return key.encode()

    管理 = 文件存储管理器().注册("local", 旧盘())
    assert 管理.下载文件("a", tmp_path / "a").read_bytes() == b"a"
    with pytest.raises(NotImplementedError):
        管理.取临时链接("a")


def test_下载拒绝覆盖符号链接(tmp_path):
    盘 = 本地文件存储(tmp_path / "库")
    盘.写入("a", b"new")
    文件, 链接 = tmp_path / "原件", tmp_path / "链接"
    文件.write_bytes(b"old")
    创建链接(链接, 文件)
    with pytest.raises(FileExistsError):
        盘.下载文件("a", 链接)
    with pytest.raises(PermissionError):
        盘.下载文件("a", 链接, 覆盖=True)
    assert 链接.is_symlink() and 文件.read_bytes() == b"old"


def test_流式上传不整段读入且异常保留目标(tmp_path):
    盘 = 本地文件存储(tmp_path)

    class 只能顺序读(BytesIO):
        def seekable(self):
            return False

        def read(self, size=-1):
            assert size > 0
            return super().read(size)

    class 故障流(只能顺序读):
        def read(self, size=-1):
            if self.tell():
                raise OSError("录音中断")
            return super().read(1)

    原件 = 只能顺序读(b"old")
    assert 盘.写入("原件", 原件)
    assert not 原件.closed
    故障 = 故障流(b"new")
    with pytest.raises(OSError, match="录音中断"):
        盘.写入("原件", 故障)
    assert not 故障.closed and 盘.读取("原件") == b"old"
    文件流 = BytesIO(b"new")
    with pytest.raises(PermissionError):
        本地文件存储(tmp_path, 只读=True).写入("原件", 文件流)
    assert 文件流.tell() == 0


def test_兼容原来的入口与英文关键字(tmp_path):
    盘 = efcFile.LocalFileStorage(storage_path=str(tmp_path))
    管理 = efcFile.FileStorageManager(default_storage="local")
    assert isinstance(盘, FileStorageInterface)
    with pytest.raises(ValueError):
        管理.get_disk()
    assert 管理.set_storage(storage_name="local", storage=盘) is 管理
    assert 管理.disk(storage_name="local") is 管理.get_disk() is 盘
    assert 管理.put(key="example.txt", data=b"This is a test file")
    assert 管理.get(key="example.txt") == b"This is a test file"
    assert 管理.exists(key="example.txt")
    assert 管理.size(key="example.txt") == 19
    assert 管理.mime_type(key="example.txt") == "text/plain"
    assert 管理.list(key="") == ["example.txt"]
    assert 管理.copy(key="example.txt", to_key="copy.txt")
    assert 管理.move(key="example.txt", to_key="moved.txt")
    assert not 管理.exists("example.txt") and 管理.exists("moved.txt")
    assert 管理.delete(key="moved.txt")
    assert 管理.list("") == ["copy.txt"]


def test_中文读写和切换默认盘(tmp_path):
    甲 = 本地文件存储(根目录=tmp_path / "甲")
    乙 = 本地文件存储(根目录=tmp_path / "乙")
    管理 = 文件存储管理器(默认存储="文档").注册(名称="文档", 存储=甲).注册("备份", 乙)
    assert 管理.写入文本(路径="报告/一.txt", 文本="早上好", 编码="gbk")
    assert 管理.取大小("报告/一.txt") == 6
    assert 管理.取MIME类型("报告/一.txt") == "text/plain"
    assert 管理.读取文本("报告/一.txt", 编码="gbk") == "早上好"
    assert 管理.磁盘("备份").写入("原始数据", 管理.读取("报告/一.txt"))
    assert 管理.磁盘() is 甲
    assert 管理.设置默认存储("备份") is 管理
    assert 管理.磁盘() is 乙
    assert 管理.读取("原始数据") == "早上好".encode("gbk")
    assert 管理.取MIME类型("原始数据") == "application/octet-stream"
    assert not 管理.存在("报告/一.txt")
    with pytest.raises(ValueError):
        管理.设置默认存储("没有这个盘")
    assert 管理.磁盘() is 乙
    assert 管理.写入("空文件", b"")
    assert 管理.读取("空文件") == b""
    with pytest.raises(FileNotFoundError):
        管理.读取("缺少")
    with pytest.raises(TypeError):
        管理.写入("空文件", "请显式编码")
    assert 管理.读取("空文件") == b""


def test_前缀列表可直接用于下一次操作(tmp_path):
    盘 = 本地文件存储(tmp_path)
    assert 盘.列举("资料/") == []
    assert 盘.写入("资料/a.txt", bytearray(b"a"))
    assert 盘.复制(路径="资料/a.txt", 目标路径="资料/二/b.txt")
    assert 盘.移动(路径="资料/二/b.txt", 目标路径="归档/c.txt")
    assert 盘.写入("资料库/文件", memoryview(b"b"))
    assert 盘.列举(前缀="资料/") == ["资料/a.txt"]
    assert 盘.列举("资料") == ["资料/a.txt", "资料库/文件"]
    assert 盘.列举() == ["归档/c.txt", "资料/a.txt", "资料库/文件"]
    assert [盘.读取(路径) for 路径 in 盘.列举()] == [b"a", b"a", b"b"]
    assert not 盘.存在("资料")
    with pytest.raises(IsADirectoryError):
        盘.删除("资料")
    assert 盘.删除("资料/a.txt")
    assert not 盘.存在("资料/a.txt")


def test_只读模式不创建目录或改动文件(tmp_path):
    with pytest.raises(FileNotFoundError):
        本地文件存储(tmp_path / "新目录", 只读=True)
    (tmp_path / "原件").write_bytes(b"old")
    盘 = 本地文件存储(tmp_path, 只读=True)
    assert 盘.读取("原件") == b"old"
    for 操作, 参数 in [
        (盘.put, ("原件", b"new")),
        (盘.删除, ("原件",)),
        (盘.复制, ("原件", "新目录/新件")),
        (盘.移动, ("原件", "新件")),
    ]:
        with pytest.raises(PermissionError):
            操作(*参数)
    assert list(tmp_path.iterdir()) == [tmp_path / "原件"]
    assert 盘.读取("原件") == b"old"


@pytest.mark.parametrize(
    "非法",
    [
        "",
        "/etc/passwd",
        "../x",
        "目录/../x",
        "./x",
        "空//x",
        "文件/",
        ".",
        "..",
        "C:/a",
        r"a\b",
        "a:b",
        "a\x00b",
        "a\nb",
        "aux.txt",
        "COM1",
        "a.",
        "a ",
    ],
)
def test_文件名不允许越界或歧义(tmp_path, 非法):
    盘 = 本地文件存储(tmp_path / "库")
    盘.写入("原件", b"old")
    for 操作, 参数 in [
        (盘.读取, (非法,)),
        (盘.写入, (非法, b"new")),
        (盘.复制, ("原件", 非法)),
        (盘.移动, ("原件", 非法)),
        (盘.删除, (非法,)),
        (盘.存在, (非法,)),
    ]:
        with pytest.raises(ValueError):
            操作(*参数)
    assert 盘.读取("原件") == b"old"


def test_同名移动保护原件(tmp_path):
    盘 = 本地文件存储(tmp_path)
    盘.写入("原件", b"old")
    for 操作 in (盘.复制, 盘.移动):
        with pytest.raises(ValueError):
            操作("原件", "原件")
    assert 盘.读取("原件") == b"old"


def test_复制中断不影响旧文件(tmp_path, monkeypatch):
    盘 = 本地文件存储(tmp_path)
    盘.写入("原件", b"old")
    盘.写入("目标", b"before")

    def 中断(源, 目标, *参数, **选项):
        目标.write(源.read(1))
        raise OSError("写入中断")

    monkeypatch.setattr(shutil, "copyfileobj", 中断)
    with pytest.raises(OSError, match="写入中断"):
        盘.复制("原件", "目标")
    assert 盘.读取("原件") == b"old"
    assert 盘.读取("目标") == b"before"
    assert 盘.列举() == ["原件", "目标"]


def 创建链接(路径: Path, 目标: Path):
    try:
        路径.symlink_to(目标, target_is_directory=目标.is_dir())
    except (NotImplementedError, OSError) as 错误:
        pytest.skip(f"当前系统不允许符号链接 {错误}")


def test_拒绝越界链接与被替换的根目录(tmp_path):
    根 = tmp_path / "库"
    外 = tmp_path / "外面"
    外.mkdir()
    (外 / "文件").write_bytes(b"old")
    盘 = 本地文件存储(根)
    创建链接(根 / "入口", 外)
    创建链接(根 / "链接", 外 / "文件")
    assert 盘.列举() == []
    for 路径 in ("入口/文件", "链接"):
        for 操作, 参数 in [(盘.读取, (路径,)), (盘.写入, (路径, b"new")), (盘.删除, (路径,))]:
            with pytest.raises(OSError):
                操作(*参数)
    根.rename(tmp_path / "移走")
    创建链接(根, 外)
    with pytest.raises(OSError):
        盘.写入("文件", b"new")
    assert (外 / "文件").read_bytes() == b"old"


@pytest.mark.skipif(os.name != "posix", reason="检查 POSIX 权限位与命名管道")
def test_覆盖保留权限且跳过特殊文件(tmp_path):
    盘 = 本地文件存储(tmp_path)
    盘.写入("配置", b"old")
    (tmp_path / "配置").chmod(0o600)
    盘.写入("配置", b"new")
    assert stat.S_IMODE((tmp_path / "配置").stat().st_mode) == 0o600
    os.mkfifo(tmp_path / "管道")
    assert 盘.列举() == ["配置"]
    with pytest.raises(OSError):
        盘.写入("管道", b"new")


def test_注册第三方存储无需重写九组中文方法(tmp_path):
    class 测试盘(FileStorageInterface):
        def put(self, key, data):
            self.数据 = data
            return True

        def get(self, key):
            return self.数据

        def delete(self, key):
            return False

        def copy(self, key, to_key):
            return False

        move = copy

        def exists(self, key):
            return True

        def size(self, key):
            return len(self.数据)

        def list(self, key):
            return ["a"]

        def mime_type(self, key):
            return "text/plain"

    管理 = 文件存储管理器().注册("local", 测试盘())
    assert 管理.写入文本("a", "早上好")
    assert 管理.磁盘().读取文本("a") == "早上好"
    assert 管理.下载文件("a", tmp_path / "a").read_text("utf-8") == "早上好"
    assert 管理.列举() == ["a"]
    assert not 管理.删除("a")
    with pytest.raises(ValueError):
        管理.注册("自身", 管理)


def test_兼容不支持目录描述符的平台(tmp_path, monkeypatch):
    from pyefun.文件存储 import _本地

    monkeypatch.setattr(_本地, "_目录描述符", False)
    盘 = 本地文件存储(tmp_path)
    assert 盘.put("A/文件", b"test")
    assert 盘.copy("A/文件", "B/文件")
    assert 盘.move("A/文件", "C/文件")
    assert 盘.get("C/文件") == b"test"
    assert 盘.delete("B/文件")
    assert 盘.list() == ["C/文件"]


@pytest.mark.skipif(os.open not in os.supports_dir_fd, reason="需要目录描述符")
def test_复制写入途中目录被换成符号链接(tmp_path, monkeypatch):
    from pyefun.文件存储 import _本地

    if not _本地._目录描述符:
        pytest.skip("当前平台没有逐层打开目录的能力")
    根, 外 = tmp_path / "库", tmp_path / "外面"
    外.mkdir()
    (外 / "文件").write_bytes(b"protected")
    盘 = 本地文件存储(根)
    盘.写入("源", b"source")
    原复制 = shutil.copyfileobj

    def 更换目录(源, 目标):
        (根 / "目标").rename(根 / "原目录")
        创建链接(根 / "目标", 外)
        原复制(源, 目标)

    monkeypatch.setattr(shutil, "copyfileobj", 更换目录)
    assert 盘.复制("源", "目标/文件")
    assert (根 / "原目录/文件").read_bytes() == b"source"
    assert (外 / "文件").read_bytes() == b"protected"


def test_跨平台路径规则在列举时也生效(tmp_path):
    盘 = 本地文件存储(tmp_path)
    盘.写入("资料/文档.txt", b"test")
    for 前缀 in ("/", "../", "./", "资料//", "C:/", "NUL/"):
        with pytest.raises(ValueError):
            盘.列举(前缀)
    if os.name == "posix":
        (tmp_path / "NUL").write_bytes(b"x")
        (tmp_path / "坏\\路径").write_bytes(b"x")
    assert 盘.列举("资料/文") == 盘.列举() == ["资料/文档.txt"]
    assert 盘.列举("资料/文档.") == ["资料/文档.txt"]
    assert 盘.列举("资料/文档 ") == []


def test_列举前缀不访问无关项的属性(tmp_path, monkeypatch):
    盘 = 本地文件存储(tmp_path)
    盘.写入("订单.csv", b"A")
    盘.写入("订单明细/第一批.csv", b"B")
    扫描 = os.scandir

    class 不可读文件:
        name = "库存.csv"

        def stat(self, *, follow_symlinks):
            raise PermissionError("不能读取库存属性")

    @contextmanager
    def 含无关项(目录):
        with 扫描(目录) as 各项:
            yield [不可读文件(), *各项]

    with monkeypatch.context() as 环境:
        环境.setattr(os, "scandir", 含无关项)
        assert 盘.列举("订单.") == ["订单.csv"]
        assert 盘.list("本月") == []

    assert 盘.列举("订") == ["订单.csv", "订单明细/第一批.csv"]
    assert 盘.列举("订单明细/第") == ["订单明细/第一批.csv"]


def test_列举排除带重解析标记的普通文件(tmp_path, monkeypatch):
    from pyefun.文件存储 import _本地

    盘 = 本地文件存储(tmp_path)
    重解析点 = Mock()
    重解析点.name = "订单.csv"
    重解析点.stat.return_value.st_mode = stat.S_IFREG
    重解析点.stat.return_value.st_file_attributes = stat.FILE_ATTRIBUTE_REPARSE_POINT
    重解析点.is_file.return_value = True
    系统 = Mock(wraps=os)
    系统.name = "nt"
    系统.scandir.return_value = nullcontext([重解析点])
    monkeypatch.setattr(_本地, "os", 系统)
    monkeypatch.setattr(_本地, "_目录描述符", False)
    assert 盘.列举("订单.") == []
    重解析点.stat.assert_called_once_with(follow_symlinks=False)
