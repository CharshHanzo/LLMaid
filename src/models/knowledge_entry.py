"""
知识库百科条目数据模型
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class KnowledgeEntry(BaseModel):
    """一条文件百科知识"""

    id: str = Field(..., description="唯一标识，如 pip_cache")
    keywords: List[str] = Field(default_factory=list, description="检索关键词")
    file_names: List[str] = Field(default_factory=list, description="具体文件名")
    extensions: List[str] = Field(default_factory=list, description="扩展名")
    description: str = Field(..., description="详细描述")
    risk_level: str = Field(..., description="低/中/高")
    suggested_action: str = Field(..., description="保留/清理/谨慎")
    related_software: Optional[str] = Field(default=None, description="关联软件")
    tips: Optional[str] = Field(default=None, description="额外提示")

    def to_text(self) -> str:
        """
        转换为 LLM 可读的文本片段
        用于注入 Agent 的 System Prompt
        """
        parts = [
            f"【{self.id}】",
            f"描述：{self.description}",
            f"风险等级：{self.risk_level}",
            f"建议操作：{self.suggested_action}",
        ]
        if self.tips:
            parts.append(f"提示：{self.tips}")
        if self.related_software:
            parts.append(f"关联软件：{self.related_software}")
        return "\n".join(parts)