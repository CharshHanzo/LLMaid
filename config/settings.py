"""
LLMaid 全局配置
所有可调参数集中管理，通过环境变量和 .env 文件配置
"""

from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional


class Settings(BaseSettings):
    """应用配置类，自动从 .env 和环境变量加载"""

    # ── OpenAI ─────────────────────────────────
    openai_api_key: str = "sk-placeholder"
    openai_model: str = "gpt-4o-mini"  # 开发期用 mini，降低成本

    # ── Embedding ──────────────────────────────
    embedding_model: str = "text-embedding-3-small"

    # ── 路径 ───────────────────────────────────
    project_root: Path = Path(__file__).parent.parent  # llmaid/
    data_dir: Path = project_root / "data"
    knowledge_base_csv: Path = data_dir / "knowledge_base" / "file_knowledge.csv"
    vector_db_dir: Path = data_dir / "vector_db" / "chroma_db"
    log_dir: Path = Path.home() / ".llmaid" / "logs"

    # ── 扫描器 ─────────────────────────────────
    max_scan_depth: int = 5
    ignore_hidden_dirs: bool = True
    max_file_size_mb: float = 1024.0  # 单文件超过 1GB 跳过并告警

    # ── RAG 检索 ──────────────────────────────
    vector_top_k: int = 5
    vector_similarity_threshold: float = 0.7
    keyword_match_boost: float = 0.1

    # ── Agent ─────────────────────────────────
    max_retries: int = 3
    default_mode: str = "dry-run"  # dry-run 或 execute
    confidence_threshold: float = 0.7  # 低于此置信度的操作标记为 review

    # ── Pydantic Settings 配置 ─────────────────
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


# 全局单例
settings = Settings()

# 确保必要目录存在
settings.log_dir.mkdir(parents=True, exist_ok=True)