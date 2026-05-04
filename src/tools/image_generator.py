import logging
from pathlib import Path

from .base_tool import BaseTool, ToolResult, ToolBackendRegistry
from ..utils.file_utils import char_card_path, ensure_dir
from ..utils.retry import retry

logger = logging.getLogger(__name__)


class ImageGenerator(BaseTool):
    name = "image_generator"
    description = "生成角色三视图"

    def __init__(self, config: dict):
        self._config = config

    async def execute(self, prompt: str, character_name: str, style: str = "anime_character_sheet", output_path: str = "") -> ToolResult:
        backend = self._get_backend()
        if backend is None:
            return ToolResult(success=False, error="后端未注册，跳过生图")

        @retry(max_attempts=3)
        async def _generate():
            return await backend.generate(prompt=prompt, style=style)

        try:
            image_bytes = await _generate()
            if output_path:
                path = output_path
            else:
                path = char_card_path(self._config.get("assets_dir", "./assets"), character_name, project_id=self._config.get("project_id", 0))
            ensure_dir(str(Path(path).parent))
            with open(path, "wb") as f:
                f.write(image_bytes)
            logger.info(f"图片已生成: {character_name} -> {path}")
            return ToolResult(success=True, data=path)
        except Exception as e:
            logger.error(f"图片生成失败 [{character_name}]: {e}")
            return ToolResult(success=False, error=str(e))

    def _get_backend(self):
        provider = self._config.get("image_provider", "volcano")
        try:
            return ToolBackendRegistry.get("image_generator", provider)
        except ValueError:
            logger.warning(f"未注册后端: image_generator/{provider}，跳过生图")
            return None
