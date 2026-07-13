"""
知识库数据加载器
从 CSV 文件加载百科条目，转为 KnowledgeEntry 列表
"""

import pandas as pd
from pathlib import Path
from typing import List

from src.models.knowledge_entry import KnowledgeEntry
from src.utils.logger import log


def _parse_list_field(value) -> List[str]:
    """
    解析 CSV 中的列表字段
    支持逗号分隔的字符串或空值

    Args:
        value: 原始值（可能是 str、float、None）

    Returns:
        解析后的字符串列表
    """
    if pd.isna(value) or value == "":
        return []
    return [item.strip() for item in str(value).split(",") if item.strip()]


def load_knowledge_entries(csv_path: str | Path) -> List[KnowledgeEntry]:
    """
    从 CSV 文件加载知识库条目

    期望的列名（对应 file_knowledge.csv）：
    id, keywords, file_names, extensions,
    description, risk_level, suggested_action,
    related_software, tips

    Args:
        csv_path: CSV 文件路径

    Returns:
        KnowledgeEntry 对象列表

    Raises:
        FileNotFoundError: CSV 文件不存在
    """
    csv_path = Path(csv_path)

    if not csv_path.exists():
        raise FileNotFoundError(f"知识库 CSV 文件不存在: {csv_path}")

    log.info(f"加载知识库: {csv_path}")

    df = pd.read_csv(csv_path, dtype=str)

    entries = []
    skipped = 0

    for _, row in df.iterrows():
        try:
            entry = KnowledgeEntry(
                id=str(row.get("id", "")).strip(),
                keywords=_parse_list_field(row.get("keywords", "")),
                file_names=_parse_list_field(row.get("file_names", "")),
                extensions=_parse_list_field(row.get("extensions", "")),
                description=str(row.get("description", "")).strip(),
                risk_level=str(row.get("risk_level", "低")).strip(),
                suggested_action=str(row.get("suggested_action", "保留")).strip(),
                related_software=(
                    str(row["related_software"]).strip()
                    if not pd.isna(row.get("related_software"))
                    else None
                ),
                tips=(
                    str(row["tips"]).strip()
                    if not pd.isna(row.get("tips"))
                    else None
                ),
            )
            entries.append(entry)
        except Exception as e:
            log.warning(f"跳过无效条目 (行 {_ + 2}): {e}")
            skipped += 1

    log.info(f"成功加载 {len(entries)} 条知识，跳过 {skipped} 条")
    return entries