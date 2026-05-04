import logging

from .base_tool import BaseTool, ToolResult, ToolBackendRegistry
from ..utils.retry import retry

logger = logging.getLogger(__name__)


class VoiceCloner(BaseTool):
    name = "voice_cloner"
    description = "上传声音样本，克隆角色专属音色"

    def __init__(self, config: dict):
        self._config = config

    async def execute(self, sample_path: str, character_name: str) -> ToolResult:
        backend = self._get_backend()
        if backend is None:
            return ToolResult(success=False, error="后端未注册，跳过音色克隆")

        @retry(max_attempts=3)
        async def _clone():
            return await backend.clone_voice(name=character_name, audio_file_path=sample_path)

        try:
            voice_id = await _clone()
            logger.info(f"音色克隆完成: {character_name} -> {voice_id}")
            return ToolResult(success=True, data=voice_id)
        except Exception as e:
            logger.error(f"音色克隆失败 [{character_name}]: {e}")
            return ToolResult(success=False, error=str(e))

    def _get_backend(self):
        provider = self._config.get("tts_provider", "alibaba")
        try:
            return ToolBackendRegistry.get("voice_cloner", provider)
        except ValueError:
            logger.warning(f"未注册后端: voice_cloner/{provider}，跳过音色克隆")
            return None
