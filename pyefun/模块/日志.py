"""创建终端日志和可按时间轮换的 UTF-8 文件日志。"""

import logging
from logging.handlers import TimedRotatingFileHandler


def 创建日志类(
    日志文件路径: str | None = None,
    显示级别: str = "info",
    日志分割时间单位: str = "D",
    备份个数: int = 3,
    fmt: str = "%(asctime)s - %(pathname)s[line:%(lineno)d] - %(levelname)s: %(message)s",
) -> logging.Logger:
    """创建独立日志器。同一路径重复配置时仅替换本工具安装的处理器。

    文件按指定单位轮换，默认每天一次，留存三份。未提供文件路径时只向终端输出。

    Args:
        日志文件路径: 追加日志的 UTF-8 文件，父目录须存在。省略时仅写入标准错误流。
        显示级别: 最低记录级别，如 `debug`、`info` 或 `warning`，不区分大小写。
        日志分割时间单位: 文件轮换单位。`S`、`M`、`H`、`D` 分别表示秒、分、时、天，`midnight` 表示午夜。
        备份个数: 最多保留的历史文件数，设为 0 时不自动删除旧备份。
        fmt: 采用百分号占位符的 logging 格式，例如 `%(levelname)s %(message)s`。

    Returns:
        按文件路径复用的 Logger。重复调用会更新该记录器的级别和本工具安装的处理器。

    Raises:
        ValueError: 日志级别、轮换时间单位或格式无效。
        OSError: 无法打开日志文件，例如父目录不存在或缺少写权限。

    Examples:
        import logging
        from pyefun.模块.日志 import 创建日志类

        日志 = 创建日志类(显示级别="warning")
        assert 日志.isEnabledFor(logging.WARNING)
        assert not 日志.isEnabledFor(logging.INFO)
    """
    logger = logging.getLogger(f"pyefun.日志.{日志文件路径 or '终端'}")
    logger.setLevel(显示级别.upper())
    logger.propagate = False
    格式 = logging.Formatter(fmt)
    处理器: list[logging.Handler] = [logging.StreamHandler()]
    if 日志文件路径:
        处理器.append(
            TimedRotatingFileHandler(
                日志文件路径, when=日志分割时间单位, backupCount=备份个数, encoding="utf-8"
            )
        )
    for 旧处理器 in list(logger.handlers):
        if 旧处理器.name == "pyefun.日志":
            logger.removeHandler(旧处理器)
            旧处理器.close()
    for 项 in 处理器:
        项.set_name("pyefun.日志")
        项.setFormatter(格式)
        logger.addHandler(项)
    return logger
