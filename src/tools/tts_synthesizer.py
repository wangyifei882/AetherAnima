import logging
from pathlib import Path

from .base_tool import BaseTool, ToolResult, ToolBackendRegistry
from ..utils.file_utils import ensure_dir
from ..utils.retry import retry

logger = logging.getLogger(__name__)


class TTSSynthesizer(BaseTool):
    name = "tts_synthesizer"
    description = "将台词文本转为语音，使用指定音色"

    def __init__(self, config: dict):
        self._config = config

    async def execute(self, text: str, voice_id: str, output_path: str, speed: float = 1.0) -> ToolResult:
        backend = self._get_backend()
        if backend is None:
            return ToolResult(success=False, error="后端未注册，跳过 TTS")

        @retry(max_attempts=3)
        async def _synthesize():
            return await backend.synthesize(text=text, voice_id=voice_id, speed=speed)

        try:
            audio_bytes = await _synthesize()
            ensure_dir(str(Path(output_path).parent))
            with open(output_path, "wb") as f:
                f.write(audio_bytes)
            logger.info(f"TTS 合成完成 -> {output_path}")
            return ToolResult(success=True, data=output_path)
        except Exception as e:
            logger.error(f"TTS 合成失败: {e}")
            return ToolResult(success=False, error=str(e))

    def _get_backend(self):
        provider = self._config.get("tts_provider", "alibaba")
        try:
            return ToolBackendRegistry.get("tts_synthesizer", provider)
        except ValueError:
            logger.warning(f"未注册后端: tts_synthesizer/{provider}，跳过 TTS")
            return None
