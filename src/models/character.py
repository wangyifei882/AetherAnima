from pydantic import BaseModel, Field


class Character(BaseModel):
    """剧本角色（三要素：外貌、性格、音色）"""
    name: str
    description: str = ""               # 外貌描述
    personality: str = ""               # 性格特征，如 "沉稳冷静、寡言"
    voice_style: str = ""               # 音色特征，如 "低沉男声、语速慢"
    prompt: str = ""                    # 生图专用 Prompt（三视图）
    role_type: str = "supporting"       # protagonist / supporting / minor
    card_image_path: str = ""           # 角色卡图片路径

    def has_card(self) -> bool:
        return bool(self.card_image_path)
