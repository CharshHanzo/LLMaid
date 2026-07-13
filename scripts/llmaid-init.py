#!/usr/bin/env python
"""
LLMaid 初始化脚本
首次运行：加载 CSV → 构建向量索引 → 持久化
"""

import sys
from pathlib import Path

# 将项目根目录加入 path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import settings
from src.rag.data_loader import load_knowledge_entries
from src.rag.vector_store import VectorStore
from src.utils.logger import setup_logger

setup_logger()


def main():
    print("🧹 LLMaid 知识库初始化")
    print(f"   CSV 路径: {settings.knowledge_base_csv}")
    print(f"   向量库路径: {settings.vector_db_dir}")
    print()

    # 加载 CSV
    try:
        entries = load_knowledge_entries(settings.knowledge_base_csv)
    except FileNotFoundError:
        print(f"❌ 知识库文件不存在: {settings.knowledge_base_csv}")
        sys.exit(1)

    if not entries:
        print("❌ 知识库为空，请检查 CSV 文件")
        sys.exit(1)

    print(f"✅ 加载了 {len(entries)} 条知识")

    # 构建索引
    store = VectorStore()
    count = store.build_index(entries, force_rebuild=True)

    print(f"✅ 索引构建完成，共 {count} 条")
    print(f"   向量库已保存到: {settings.vector_db_dir}")


if __name__ == "__main__":
    main()