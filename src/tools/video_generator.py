import logging
from pathlib import Path

from .base_tool import BaseTool, ToolResult, ToolBackendRegistry
from ..utils.file_utils import ensure_dir
from ..utils.retry import retry

logger = logging.getLogger(__name__)


class VideoGenerator(BaseTool):
    name = "video_generator"
    description = "生成分镜视频，支持角色参考图 + 首帧垫图"

    def __init__(self, config: dict):
        self._config = config

    async def execute(
        self,
        prompt: str,
        output_path: str,
        character_refs: list[str] | None = None,
        first_frame_ref: str | None = None,
        duration: float = 5.0,
        resolution: str = "1080p",
    ) -> ToolResult:
        backend = self._get_backend()
        if backend is None:
            return ToolResult(success=False, error="后端未注册，跳过视频生成")

        try:
            video_bytes = await backend.generate(
                prompt=prompt,
                image_refs=character_refs or [],
                first_frame=first_frame_ref,
                duration=duration,
                resolution=resolution,
            )
            ensure_dir(str(Path(output_path).parent))
            with open(output_path, "wb") as f:
                f.write(video_bytes)
            logger.info(f"视频生成完成 -> {output_path}")
            return ToolResult(success=True, data=output_path)
        except Exception as e:
            logger.error(f"视频生成失败: {e}")
            return ToolResult(success=False, error=str(e))

    def _get_backend(self):
        provider = self._config.get("video_provider", "jimeng")
        try:
            return ToolBackendRegistry.get("video_generator", provider)
        except ValueError:
            logger.warning(f"未注册后端: video_generator/{provider}，跳过视频生成")
            return None
