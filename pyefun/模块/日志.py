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
