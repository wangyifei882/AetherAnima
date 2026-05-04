from pydantic import BaseModel, Field


class Scene(BaseModel):
    """剧本中的场景"""
    name: str                           # 场景名称，如 "对抗路草丛"
    description: str = ""               # 场景文字描述
    visual_elements: str = ""           # 视觉元素，如 "草丛、晨光、远处山峦"
    prompt: str = ""                    # 生图专用 Prompt
    image_path: str = ""               # 生成的场景图片路径

    def has_image(self) -> bool:
        return bool(self.image_path)
