"""检查安装依赖的边界，仅按文件名判断本地配置是否误入发行物。"""

import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from scripts.check_dist import check_public_paths, install_targets


def test_备用转码器按需安装():
    配置 = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text("utf-8"))
    项目 = 配置["project"]
    开发 = 配置["dependency-groups"]

    def 包名(依赖):
        return {canonicalize_name(Requirement(声明).name) for 声明 in 依赖}

    assert "imageio-ffmpeg" in 包名(项目["optional-dependencies"]["video"])
    for 依赖 in (项目["dependencies"], 开发["dev"], 开发["verify"]):
        assert "imageio-ffmpeg" not in 包名(依赖)


@pytest.mark.parametrize(
    "用例, 预期",
    [
        ("pil", {"pillow"}),
        ("qr", {"pillow", "qrcode"}),
        ("qr-read", {"pillow", "qrcode", "pyzbar"}),
        ("selenium", {"selenium"}),
    ],
)
def test_单项安装不带入整组(tmp_path, 用例, 预期):
    文件 = tmp_path / "示例.whl"
    安装包, *依赖 = install_targets(文件, 用例)
    assert 安装包 == str(文件)
    assert {canonicalize_name(Requirement(项).name) for 项 in 依赖} == 预期


@pytest.mark.parametrize(
    "路径", ["示例/.env", "test.env", ".env.local", "目录/登录.cookie", "OLD.COOKIE"]
)
def test_拒绝本地配置和会话文件名(路径):
    with pytest.raises(ValueError, match="本地配置或会话文件"):
        check_public_paths(["pyefun/__init__.py", 路径])


def test_保留示例和同名模块():
    check_public_paths(["示例/.env.example", "pyefun/cookie.py", "文档/读取.env.md"])
