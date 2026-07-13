"""
通用工具函数
- 关键词提取
- 路径处理
- 大小格式化
"""

import re
import os
from pathlib import Path
from typing import List


# ── 已知的高关注目录名 ────────────────────────
KNOWN_DIRS = {
    "__pycache__", "node_modules", ".venv", "venv",
    ".git", ".svn", ".hg",
    "dist", "build", "target",
    ".cache", ".pytest_cache", ".mypy_cache",
    ".tox", ".eggs",
}


# ── 关键词匹配规则 ────────────────────────────
KEYWORD_PATTERNS = [
    (r"cache", "cache"),
    (r"temp|tmp", "temp"),
    (r"log(s)?", "log"),
    (r"backup", "backup"),
    (r"dump|crash", "crash"),
    (r"node_modules", "node_modules"),
    (r"__pycache__", "pycache"),
    (r"\.pyc$", "pyc"),
    (r"\.o$|\.obj$", "object_file"),
    (r"\.dSYM", "debug_symbol"),
    (r"thumbs\.db", "thumbs"),
    (r"\.DS_Store", "ds_store"),
]


def extract_keywords_from_path(path: str) -> List[str]:
    """
    从文件路径中提取关键词

    Args:
        path: 文件或目录路径

    Returns:
        去重后的关键词列表
    """
    keywords = []
    path_lower = path.lower()

    # 1. 检查是否包含已知目录名
    for known_dir in KNOWN_DIRS:
        if known_dir.lower() in path_lower.split(os.sep):
            keywords.append(known_dir)

    # 2. 正则匹配
    for pattern, keyword in KEYWORD_PATTERNS:
        if re.search(pattern, path_lower, re.IGNORECASE):
            keywords.append(keyword)

    # 3. 提取扩展名（去除点号）
    ext = Path(path).suffix.lower()
    if ext:
        keywords.append(ext.lstrip("."))

    # 去重并保持顺序
    seen = set()
    unique_keywords = []
    for kw in keywords:
        if kw not in seen:
            seen.add(kw)
            unique_keywords.append(kw)

    return unique_keywords


def format_size(size_bytes: int) -> str:
    """
    将字节数转换为人类可读的格式

    Args:
        size_bytes: 字节数

    Returns:
        格式化后的字符串，如 "1.5 GB"

    Examples:
        >>> format_size(1024)
        '1.00 KB'
        >>> format_size(1572864)
        '1.50 MB'
    """
    if size_bytes < 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(size_bytes)
    unit_index = 0

    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1

    if unit_index == 0:
        return f"{int(size)} {units[unit_index]}"
    else:
        return f"{size:.2f} {units[unit_index]}"


def normalize_path(path: str) -> str:
    """
    规范化路径（转为绝对路径，展开 ~ 和 ..）

    Args:
        path: 原始路径字符串

    Returns:
        规范化的绝对路径
    """
    return str(Path(path).expanduser().resolve())


def is_safe_path(path: str, allowed_roots: List[str] | None = None) -> bool:
    """
    检查路径是否在允许的根目录范围内

    Args:
        path: 要检查的路径
        allowed_roots: 允许的根目录列表，默认为用户家目录

    Returns:
        路径是否安全
    """
    if allowed_roots is None:
        allowed_roots = [str(Path.home())]

    try:
        resolved = Path(path).resolve()
    except (OSError, RuntimeError):
        return False

    for root in allowed_roots:
        try:
            root_resolved = Path(root).resolve()
            # 检查 resolved 是否是 root_resolved 的子路径
            resolved.relative_to(root_resolved)
            return True
        except ValueError:
            continue

    return False