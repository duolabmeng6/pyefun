"""显式运行服务集成测试时使用本机 Docker 的一次性容器。"""

import os
import subprocess
import time

import pytest


@pytest.fixture
def 临时容器(request):
    """只向本机回环地址映射随机端口，测试失败时也清除容器和匿名卷。"""

    def 启动(镜像, 端口, *, 就绪命令=(), **环境):
        命令 = ["docker", "run", "--rm", "-d", "-p", f"127.0.0.1::{端口}"]
        for 名称 in 环境:
            命令.extend(["-e", 名称])
        容器 = subprocess.check_output([*命令, 镜像], env={**os.environ, **环境}, text=True).strip()
        request.addfinalizer(lambda: subprocess.run(["docker", "rm", "-fv", 容器], check=True))
        if 就绪命令:
            截止 = time.monotonic() + 90
            while subprocess.run(
                ["docker", "exec", 容器, *就绪命令], capture_output=True, timeout=10
            ).returncode:
                if time.monotonic() >= 截止:
                    pytest.fail(f"{镜像} 未能在限时内就绪")
                time.sleep(0.5)
        映射 = subprocess.check_output(["docker", "port", 容器, str(端口)], text=True)
        return int(映射.removeprefix("127.0.0.1:"))

    return 启动
