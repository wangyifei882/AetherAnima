import logging
from pathlib import Path

from .base_tool import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class SoundEffectLib(BaseTool):
    name = "sound_effect_lib"
    description = "匹配或生成音效"

    def __init__(self, config: dict):
        self._library_path = config.get("sfx_local_library_path", "./assets/audio/sfx_library")

    async def execute(self, description: str, duration: float) -> ToolResult:
        # 先查本地音效库
        match = self._search_local(description)
        if match:
            return ToolResult(success=True, data=[(match, 0.0)])

        # 无匹配 → 生成静默片（占位，待接入 AI 音效 API）
        logger.warning(f"未匹配到音效 '{description}'，使用静默替代")
        return ToolResult(success=True, data=[(self._silence_path(duration), 0.0)])

    def _search_local(self, description: str) -> str | None:
        lib = Path(self._library_path)
        if not lib.exists():
            return None
        keywords = description.replace("、", " ").replace("，", " ").split()
        for f in lib.iterdir():
            name = f.stem.lower()
            if any(kw in name for kw in keywords):
                return str(f)
        return None

    def _silence_path(self, duration: float) -> str:
        """返回静默音频路径（需在首次运行时预生成）"""
        return ""
