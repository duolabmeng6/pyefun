"""仅按文件名检查误提交的运行状态，避免读取或打印内容。"""

import pytest

from scripts.check_dist import check_public_paths


@pytest.mark.parametrize(
    "路径", ["示例/.env", "test.env", ".env.local", "目录/登录.cookie", "OLD.COOKIE"]
)
def test_拒绝本地配置和会话文件名(路径):
    with pytest.raises(ValueError, match="本地配置或会话文件"):
        check_public_paths(["pyefun/__init__.py", 路径])


def test_保留示例和同名模块():
    check_public_paths(["示例/.env.example", "pyefun/cookie.py", "文档/读取.env.md"])
