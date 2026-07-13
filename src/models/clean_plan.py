"""
清理计划数据模型
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Literal

# 定义允许的操作类型
ActionType = Literal["delete", "archive", "keep", "review"]


class CleanAction(BaseModel):
    """一条具体的清理建议"""

    file_path: str = Field(..., description="文件路径")
    action: ActionType = Field(..., description="建议操作：delete/archive/keep/review")
    reason: str = Field(..., description="建议理由")
    confidence: float = Field(..., ge=0.0, le=1.0, description="置信度 [0, 1]")
    knowledge_ref: Optional[str] = Field(default=None, description="引用的知识库条目 ID")


class CleanPlan(BaseModel):
    """一个完整的清理计划"""

    actions: List[CleanAction] = Field(default_factory=list)
    total_files_scanned: int = Field(default=0)
    total_size_mb: float = Field(default=0.0)
    estimated_savings_mb: float = Field(default=0.0)
    summary: str = Field(default="")

    @property
    def high_confidence_actions(self) -> List[CleanAction]:
        """筛选高置信度的清理操作"""
        return [a for a in self.actions if a.confidence >= 0.8]

    @property
    def review_actions(self) -> List[CleanAction]:
        """筛选需要人工审核的操作"""
        return [a for a in self.actions if a.action == "review" or a.confidence < 0.7]