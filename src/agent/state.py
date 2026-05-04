from __future__ import annotations

from dataclasses import field, dataclass
from typing import Optional

from ..models import Character, Shot, ShotAssets, Scene, ReviewStatus


@dataclass
class DirectorAgentState:
    """导演 Agent 工作流状态"""

    # 输入
    project_id: int = 0
    raw_script: str = ""

    # 剧本解析结果
    characters: list[Character] = field(default_factory=list)
    scenes: list[Scene] = field(default_factory=list)
    shots: list[Shot] = field(default_factory=list)

    # 资产注册表
    character_cards: dict[str, str] = field(default_factory=dict)   # 角色名 → 图片路径
    scene_images: dict[str, str] = field(default_factory=dict)      # 场景名 → 图片路径

    # 渲染进度
    current_shot_index: int = 0
    last_frame_path: Optional[str] = None
    shot_assets: dict[int, ShotAssets] = field(default_factory=dict)

    # 最终输出
    output_video_path: Optional[str] = None

    # 人工审核
    review_status: str = ReviewStatus.PENDING.value
    review_feedback: str = ""

    # 工具配置（运行前注入）
    tools_config: dict = field(default_factory=dict)
