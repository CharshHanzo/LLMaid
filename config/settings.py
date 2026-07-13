"""
LLMaid 全局配置
"""

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """应用配置类"""

    # ── 阿里云百炼（仅 LLM）────────────────────
    openai_api_key: str = "sk-placeholder"
    openai_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    openai_model: str = "qwen-plus"

    # ── 本地 Embedding ─────────────────────────
    embedding_model: str = "models/all-MiniLM-L6-v2" # 本地模型名

    # ── 路径 ───────────────────────────────────
    project_root: Path = Path(__file__).parent.parent
    data_dir: Path = project_root / "data"
    knowledge_base_csv: Path = data_dir / "knowledge_base" / "file_knowledge.csv"
    vector_db_dir: Path = data_dir / "vector_db" / "chroma_db"
    log_dir: Path = Path.home() / ".llmaid" / "logs"

    # ── 扫描器 ─────────────────────────────────
    max_scan_depth: int = 5
    ignore_hidden_dirs: bool = True
    max_file_size_mb: float = 1024.0

    # ── RAG 检索 ──────────────────────────────
    vector_top_k: int = 5
    vector_similarity_threshold: float = 0.2

    # ── Agent ─────────────────────────────────
    max_retries: int = 3
    default_mode: str = "dry-run"
    confidence_threshold: float = 0.7

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


settings = Settings()
settings.log_dir.mkdir(parents=True, exist_ok=True)