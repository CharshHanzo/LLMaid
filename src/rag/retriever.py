"""
混合检索器
向量检索 + 关键词精确过滤 + 兜底策略
"""

from typing import List, Optional

from src.models.knowledge_entry import KnowledgeEntry
from src.rag.vector_store import VectorStore
from src.utils.logger import log


class HybridRetriever:
    """
    混合检索器

    检索流程：
    1. 向量检索 Top5（相似度阈值 0.7）
    2. 关键词精确过滤（扩展名 / 文件名匹配）
    3. 兜底：过滤后为空 → 返回向量检索 Top1
    """

    def __init__(
        self,
        vector_store: VectorStore,
        all_entries: List[KnowledgeEntry],
    ):
        """
        Args:
            vector_store: 向量存储实例
            all_entries: 全部知识库条目（用于精确匹配回查）
        """
        self.vector_store = vector_store
        self.all_entries = all_entries

        # 构建快速查找索引
        self._entry_map: dict[str, KnowledgeEntry] = {
            e.id: e for e in all_entries
        }

        # 构建扩展名 → 条目 ID 的索引
        self._ext_index: dict[str, List[str]] = {}
        # 构建文件名 → 条目 ID 的索引
        self._name_index: dict[str, List[str]] = {}
        # 构建关键词 → 条目 ID 的索引
        self._keyword_index: dict[str, List[str]] = {}

        for entry in all_entries:
            for ext in entry.extensions:
                ext_lower = ext.lower().lstrip(".")
                self._ext_index.setdefault(ext_lower, []).append(entry.id)
            for name in entry.file_names:
                name_lower = name.lower()
                self._name_index.setdefault(name_lower, []).append(entry.id)
            for kw in entry.keywords:
                kw_lower = kw.lower()
                self._keyword_index.setdefault(kw_lower, []).append(entry.id)

    def retrieve(
        self,
        query: str,
        keywords: Optional[List[str]] = None,
        top_k: int = 3,
    ) -> List[KnowledgeEntry]:
        """
        执行混合检索

        Args:
            query: 用户查询文本（可以是自然语言或文件路径）
            keywords: 从文件路径提取的关键词
            top_k: 最终返回的结果数

        Returns:
            匹配的知识库条目列表，按相关度排序
        """
        from config.settings import settings

        # ── 阶段 1：向量检索 ─────────────────
        # 向量检索时先用较低阈值，保留更多候选
        vector_results = self.vector_store.similarity_search(
            query=query,
            k=settings.vector_top_k,
            threshold=settings.vector_similarity_threshold,
        )

        # 兜底：如果无结果，用 0 阈值再试一次
        if not vector_results:
            vector_results = self.vector_store.similarity_search(
                query=query,
                k=settings.vector_top_k,
                threshold=0.0,
            )

        if not vector_results:
            log.debug(f"向量检索无结果")
            return []

        candidate_ids = [r["id"] for r in vector_results]

        log.debug(f"向量检索获得 {len(candidate_ids)} 个候选: {candidate_ids}")

        # ── 阶段 2：关键词精确过滤 ─────────────
        if keywords:
            filtered = self._keyword_filter(candidate_ids, keywords)
            if filtered:
                candidate_ids = filtered
                log.debug(f"关键词过滤后剩余 {len(candidate_ids)} 个: {candidate_ids}")
            else:
                # 兜底：保留原向量检索结果
                log.debug("关键词过滤后为空，触发兜底策略")
        else:
            log.debug("无关键词，跳过精确过滤")

        # ── 阶段 3：兜底 ──────────────────────
        # 如果最终仍然为空，回退到向量检索 Top1
        if not candidate_ids and vector_results:
            candidate_ids = [vector_results[0]["id"]]
            log.debug(f"兜底策略：使用向量检索 Top1 ({candidate_ids[0]})")

        # ── 阶段 4：转为 KnowledgeEntry ───────
        results = []
        for cid in candidate_ids[:top_k]:
            if cid in self._entry_map:
                results.append(self._entry_map[cid])

        # 按向量检索顺序排序
        id_order = {r["id"]: i for i, r in enumerate(vector_results)}
        results.sort(key=lambda e: id_order.get(e.id, 999))

        return results

    def _keyword_filter(
        self,
        candidate_ids: List[str],
        keywords: List[str],
    ) -> List[str]:
        """
        使用关键词精确过滤候选列表

        匹配规则：
        - 扩展名匹配（如 .log, .pyc）
        - 文件名匹配（如 __pycache__, node_modules）
        - 关键词匹配（如 cache, temp）

        Args:
            candidate_ids: 向量检索候选 ID 列表
            keywords: 从文件路径提取的关键词

        Returns:
            过滤后的 ID 列表
        """
        matched_ids = set()

        for kw in keywords:
            kw_lower = kw.lower()

            # 扩展名匹配
            if kw_lower in self._ext_index:
                for eid in self._ext_index[kw_lower]:
                    if eid in candidate_ids:
                        matched_ids.add(eid)

            # 文件名匹配
            if kw_lower in self._name_index:
                for eid in self._name_index[kw_lower]:
                    if eid in candidate_ids:
                        matched_ids.add(eid)

            # 关键词匹配
            if kw_lower in self._keyword_index:
                for eid in self._keyword_index[kw_lower]:
                    if eid in candidate_ids:
                        matched_ids.add(eid)

        return list(matched_ids)

    def retrieve_by_ext(self, extension: str) -> List[KnowledgeEntry]:
        """按扩展名直接查找（不走向量检索）"""
        ext = extension.lower().lstrip(".")
        ids = self._ext_index.get(ext, [])
        return [self._entry_map[eid] for eid in ids if eid in self._entry_map]

    def retrieve_by_name(self, name: str) -> List[KnowledgeEntry]:
        """按文件名直接查找（不走向量检索）"""
        name_lower = name.lower()
        ids = self._name_index.get(name_lower, [])
        return [self._entry_map[eid] for eid in ids if eid in self._entry_map]