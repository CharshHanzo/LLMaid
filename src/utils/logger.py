"""
LLMaid 日志系统
基于 Loguru，支持彩色输出、自动轮转、多级别日志
"""

import sys
from pathlib import Path
from loguru import logger

from config.settings import settings


def setup_logger(
    log_level: str = "INFO",
    enable_file: bool = True,
) -> "logger":
    """
    初始化日志系统

    Args:
        log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR)
        enable_file: 是否写入文件

    Returns:
        配置好的 logger 实例
    """
    # 移除默认 handler
    logger.remove()

    # ── 控制台输出（带颜色） ─────────────────
    logger.add(
        sys.stderr,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
        level=log_level,
        colorize=True,
    )

    # ── 文件输出（持久化） ────────────────────
    if enable_file:
        log_path = settings.log_dir / "llmaid_{time:YYYY-MM-DD}.log"
        logger.add(
            str(log_path),
            rotation="10 MB",      # 单文件 10MB 自动轮转
            retention="30 days",   # 保留 30 天
            compression="zip",     # 旧日志压缩
            level="DEBUG",
            format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
        )

    return logger


# 模块级 logger 实例，其他模块直接 import
log = logger