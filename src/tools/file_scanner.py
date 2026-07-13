"""
文件扫描器
递归扫描指定目录，返回文件信息列表
"""

import os
import time
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Generator

from tqdm import tqdm

from config.settings import settings
from src.utils.logger import log


def _iter_files(
    root_dir: str,
    max_depth: int = 5,
) -> Generator[Path, None, None]:
    """
    递归遍历目录，生成文件路径

    Args:
        root_dir: 根目录
        max_depth: 最大递归深度

    Yields:
        文件或目录的 Path 对象
    """
    root = Path(root_dir).resolve()

    for entry in root.rglob("*"):
        try:
            # 计算深度
            rel_path = entry.relative_to(root)
            depth = len(rel_path.parts)

            if depth > max_depth:
                continue

            # 跳过隐藏目录（但保留 .Trash 等已知特殊目录）
            if settings.ignore_hidden_dirs and _is_hidden_dir(entry):
                continue

            yield entry

        except PermissionError:
            log.warning(f"权限不足，跳过: {entry}")
            continue
        except OSError as e:
            log.warning(f"无法访问，跳过: {entry}, 原因: {e}")
            continue


def _is_hidden_dir(path: Path) -> bool:
    """
    检查路径是否为隐藏目录

    隐藏目录定义：
    - 以 . 开头（如 .git, .cache）
    - 排除已知的特殊目录（如 .Trash）
    """
    if not path.is_dir():
        return False

    name = path.name
    if not name.startswith("."):
        return False

    # 这些隐藏目录是我们可能想清理的，不过滤掉
    ALLOWED_HIDDEN = {".Trash", ".Trashes"}

    return name not in ALLOWED_HIDDEN


def _get_file_info(path: Path, root_dir: str) -> Optional[dict]:
    """
    获取单个文件/目录的详细信息

    Args:
        path: 文件路径
        root_dir: 扫描根目录

    Returns:
        文件信息字典，如果文件过大则返回 None
    """
    try:
        stat = path.stat()
    except OSError:
        return None

    is_dir = path.is_dir()

    # 目录大小先设为 0（后续可递归计算，但开销大）
    if is_dir:
        size_bytes = 0
    else:
        size_bytes = stat.st_size

    size_mb = size_bytes / (1024 * 1024)

    # 跳过超大文件
    if size_mb > settings.max_file_size_mb and not is_dir:
        log.warning(f"文件过大 ({size_mb:.1f} MB)，跳过: {path}")
        return None

    return {
        "path": str(path.resolve()),
        "name": path.name,
        "size_mb": round(size_mb, 2),
        "extension": path.suffix.lower() if not is_dir else "",
        "mtime": datetime.fromtimestamp(stat.st_mtime),
        "is_dir": is_dir,
        "parent_dir": str(path.parent.resolve()),
    }


def scan_directory(
    path: str,
    max_depth: int | None = None,
    show_progress: bool = True,
) -> List[dict]:
    """
    递归扫描目录，返回所有文件和子目录的信息

    Args:
        path: 要扫描的目录路径
        max_depth: 最大深度，默认使用配置文件中的值
        show_progress: 是否显示进度条

    Returns:
        文件信息字典列表，按路径排序

    Raises:
        FileNotFoundError: 目录不存在
        NotADirectoryError: 路径不是目录
    """
    if max_depth is None:
        max_depth = settings.max_scan_depth

    root = Path(path).expanduser().resolve()

    if not root.exists():
        raise FileNotFoundError(f"目录不存在: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"路径不是目录: {root}")

    log.info(f"开始扫描目录: {root} (最大深度: {max_depth})")

    start_time = time.time()
    files = []

    # 先收集所有条目
    entries = list(_iter_files(str(root), max_depth=max_depth))

    # 带进度条处理
    iterator = tqdm(entries, desc="扫描文件中", unit="个") if show_progress else entries

    for entry in iterator:
        info = _get_file_info(entry, str(root))
        if info:
            files.append(info)

    # 按路径排序
    files.sort(key=lambda f: f["path"])

    elapsed = time.time() - start_time
    total_size = sum(f["size_mb"] for f in files)
    file_count = sum(1 for f in files if not f["is_dir"])
    dir_count = sum(1 for f in files if f["is_dir"])

    log.info(
        f"扫描完成: {len(files)} 个条目 "
        f"({file_count} 个文件, {dir_count} 个目录), "
        f"总大小 {total_size:.2f} MB, "
        f"耗时 {elapsed:.2f} 秒"
    )

    return files


# ── 便捷函数：扫描并打印摘要 ─────────────────
def scan_summary(path: str, max_depth: int | None = None) -> None:
    """
    扫描目录并打印人类可读的摘要

    Args:
        path: 目录路径
        max_depth: 最大深度
    """
    from src.utils.helpers import format_size

    files = scan_directory(path, max_depth=max_depth, show_progress=False)

    if not files:
        print(f"目录 '{path}' 中没有找到文件")
        return

    total_size = sum(f["size_mb"] for f in files)
    by_ext: dict[str, int] = {}
    for f in files:
        ext = f["extension"] or "(无扩展名)"
        by_ext[ext] = by_ext.get(ext, 0) + 1

    print(f"\n📁 扫描目录: {Path(path).resolve()}")
    print(f"📊 总计: {len(files)} 个条目, {format_size(int(total_size * 1024 * 1024))}")
    print(f"\n按扩展名统计 (Top 10):")
    for ext, count in sorted(by_ext.items(), key=lambda x: -x[1])[:10]:
        print(f"  {ext:20s} {count:5d} 个")