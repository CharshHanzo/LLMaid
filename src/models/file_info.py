"""
文件信息数据模型
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class FileInfo(BaseModel):
    """单个文件的完整描述"""

    path: str = Field(..., description="文件或目录的绝对路径")
    name: str = Field(..., description="文件或目录名")
    size_mb: float = Field(..., description="大小（MB）")
    extension: str = Field(default="", description="扩展名，如 .log")
    mtime: datetime = Field(..., description="最后修改时间")
    is_dir: bool = Field(default=False, description="是否为目录")
    parent_dir: str = Field(default="", description="父目录路径")

    # ── RAG 增强字段 ─────────────────
    knowledge: Optional[str] = Field(default=None, description="百科解释")
    risk_level: Optional[str] = Field(default=None, description="低/中/高")
    suggested_action: Optional[str] = Field(default=None, description="保留/清理/谨慎")
    confidence: Optional[float] = Field(default=None, description="决策置信度 [0, 1]")


class ScanResult(BaseModel):
    """一次目录扫描的结果"""

    files: List[FileInfo] = Field(default_factory=list)
    total_count: int = Field(default=0)
    total_size_mb: float = Field(default=0.0)
    scan_time: datetime = Field(default_factory=datetime.now)
    root_dir: str = Field(default="")