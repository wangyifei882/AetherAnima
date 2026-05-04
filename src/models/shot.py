from typing import Optional

from pydantic import BaseModel, Field

from .enums import ShotStatus


class SubtitleConfig(BaseModel):
    enabled: bool = True
    position: str = "bottom_center"
    font_size: int = 48
    font_color: str = "#FFFFFF"
    outline_color: str = "#000000"
    outline_width: int = 2


class ShotPromptTemplate(BaseModel):
    """分镜六要素"""
    camera_movement: str = "固定机位"
    character_action: str = ""
    expression: str = ""
    dialogue: str = ""
    has_speech: bool = False
    sound_effects: str = ""
    subtitle_config: SubtitleConfig = Field(default_factory=SubtitleConfig)


class Shot(BaseModel):
    index: int
    scene_description: str = ""
    scene_name: str = ""                   # 关联的场景名
    characters_in_shot: list[str] = Field(default_factory=list)
    duration_seconds: float = 5.0          # 该分镜时长（秒）
    need_prev_tail_frame: bool = False     # LLM 判断是否需要上一帧尾帧
    prompt: ShotPromptTemplate = Field(default_factory=ShotPromptTemplate)
    status: ShotStatus = ShotStatus.PENDING


class ShotAssets(BaseModel):
    video_path: Optional[str] = None
    tail_frame_path: Optional[str] = None
