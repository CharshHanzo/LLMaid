"""
Chroma 向量存储
使用本地 Sentence Transformers 模型，无需联网
"""

from pathlib import Path
from typing import List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer

from src.models.knowledge_entry import KnowledgeEntry
from src.utils.logger import log


# 全局模型缓存（避免重复加载）
_MODEL_CACHE: dict[str, SentenceTransformer] = {}


def _get_embedding_model(model_name: str) -> SentenceTransformer:
    """获取或加载本地 embedding 模型"""
    if model_name not in _MODEL_CACHE:
        log.info(f"加载本地 embedding 模型: {model_name}")
        _MODEL_CACHE[model_name] = SentenceTransformer(model_name)
    return _MODEL_CACHE[model_name]


class VectorStore:
    """Chroma 向量数据库封装（本地 embedding）"""

    def __init__(
        self,
        persist_dir: str | Path | None = None,
        collection_name: str = "file_knowledge",
    ):
        if persist_dir is None:
            from config.settings import settings
            persist_dir = settings.vector_db_dir

        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name

        # 加载本地 embedding 模型
        from config.settings import settings as s
        self.model = SentenceTransformer(
            str(Path(__file__).parent.parent.parent / s.embedding_model)
        )

        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )

        self.collection: Optional[chromadb.Collection] = None
        log.debug(f"VectorStore 初始化完成，模型: {s.embedding_model}")

    def _get_or_create_collection(self) -> chromadb.Collection:
        try:
            return self.client.get_collection(self.collection_name)
        except Exception:
            log.info(f"创建新 collection: {self.collection_name}")
            return self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "LLMaid 文件知识库"},
            )

    def build_index(
        self,
        entries: List[KnowledgeEntry],
        force_rebuild: bool = False,
    ) -> int:
        if force_rebuild:
            self.clear()

        self.collection = self._get_or_create_collection()

        ids = []
        documents = []
        metadatas = []

        for entry in entries:
            ids.append(entry.id)
            documents.append(entry.to_text())
            metadatas.append({
                "keywords": ",".join(entry.keywords),
                "extensions": ",".join(entry.extensions),
                "risk_level": entry.risk_level,
                "suggested_action": entry.suggested_action,
            })

        log.info(f"开始本地向量化 {len(documents)} 条知识...")
        embeddings = self.model.encode(
            documents,
            show_progress_bar=True,
            convert_to_numpy=True,
        )

        self.collection.add(
            ids=ids,
            embeddings=embeddings.tolist(),
            documents=documents,
            metadatas=metadatas,
        )

        log.info(f"索引构建完成，共 {len(ids)} 条")
        return len(ids)

    def similarity_search(
        self,
        query: str,
        k: int = 5,
        threshold: float | None = None,
    ) -> List[dict]:
        if threshold is None:
            from config.settings import settings
            threshold = settings.vector_similarity_threshold

        if self.collection is None:
            self.collection = self._get_or_create_collection()

        query_embedding = self.model.encode(
            query,
            convert_to_numpy=True,
        )

        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=k,
        )

        output = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                distance = results["distances"][0][i] if results["distances"] else 1.0
                similarity = 1.0 - distance

                if similarity < threshold:
                    continue

                output.append({
                    "id": doc_id,
                    "document": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "similarity": round(similarity, 4),
                })

        return output

    def clear(self):
        try:
            self.client.delete_collection(self.collection_name)
            self.collection = None
            log.info(f"已删除 collection: {self.collection_name}")
        except Exception:
            pass

    def count(self) -> int:
        if self.collection is None:
            self.collection = self._get_or_create_collection()
        return self.collection.count()