# 维护 PyEfun

- 开始前读 docs/文档导航.md、docs/决策记录 和最近的开发日志，检查 git status。保留用户改动。old_20261219 是只读快照。
- 使用 Python 3.11 及以上。运行 uv sync --locked 安装开发工具。使用 uv run --locked python -m pytest 运行离线测试。不要在导入、示例或默认测试中访问外部服务、安装依赖、打印配置值或改动用户文件。
- 保留中文名称、精易下划线别名、中文关键字、返回约定、旧模块导入和 from pyefun import *。新代码显式导入。改公开行为前先查接口清单和测试，记录兼容性影响。
- 提交前按 .agents/skills/项目维护/SKILL.md 核验代码、示例、手册和发行物。按任务分批提交，中文说明结果。标签与 PyPI 发布由作者决定。
