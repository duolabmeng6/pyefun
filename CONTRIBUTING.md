# 贡献 PyEfun

请向 master 提交小范围改动。先阅读 [AGENTS.md](AGENTS.md) 和[维护规范](docs/开发规范/维护手册.md)。报告缺陷时提供 Python 版本、系统、最小示例、预期和实际结果，移除凭据与个人数据。

从仓库根目录执行以下命令。verify 依赖组提供无界面 OpenCV、绘图、二维码、任务调度和协程的本地验证。二维码识别还需要系统 zbar，媒体集成测试需要 ffmpeg 和 ffprobe。默认开发环境不再附带 FFmpeg。需要备用转码程序时，按[选装说明](docs/开发规范/版本发布.md#本地核验)启用 video。

```bash
uv sync --locked --group verify
uv run --locked --group verify python -m pytest -ra --cov=pyefun
uv run --locked ruff check pyefun tests scripts 示例代码
uv run --locked ruff format --check pyefun tests scripts 示例代码
uv run --locked pyright
uv run --locked python scripts/manual.py
uv run --locked mkdocs build --strict
```

检查生成的手册差异后一起提交。类型检查先覆盖核心包，选装驱动的动态类型在独立测试中验证。无法运行的服务务必注明条件。更多步骤见[发布规范](docs/开发规范/版本发布.md)。
