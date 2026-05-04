from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from .enums import ProjectStatus


class ProjectConfig(BaseModel):
    """项目级配置，从 YAML 加载后合并"""
    project_id: int = 0
    project_name: str = ""
    default_subtitle_font: str = "NotoSansSC-Regular"
    default_subtitle_size: int = 48
    default_subtitle_position: str = "bottom_center"


class Project(BaseModel):
    id: int = 0
    name: str = ""
    raw_script: str = ""
    status: ProjectStatus = ProjectStatus.DRAFT
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
