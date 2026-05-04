import logging
import os
import subprocess

from .base_tool import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class FrameExtractor(BaseTool):
    name = "frame_extractor"
    description = "提取视频最后一帧作为尾帧图片"

    def __init__(self, ffmpeg_bin: str = ""):
        self._bin = ffmpeg_bin.rstrip("/\\") if ffmpeg_bin else ""

    def _ff(self, name: str) -> str:
        if self._bin:
            exe = os.path.join(self._bin, f"{name}.exe" if os.name == "nt" else name)
            if os.path.exists(exe):
                return exe
        return name

    async def execute(self, video_path: str, output_path: str) -> ToolResult:
        try:
            ffmpeg = self._ff("ffmpeg")
            # 用 -sseof 从文件末尾回溯 1 秒截取最后一帧
            subprocess.run(
                [ffmpeg, "-y", "-sseof", "-1", "-i", video_path,
                 "-update", "1", "-q:v", "2", "-vframes", "1", output_path],
                capture_output=True, check=True,
            )
            logger.info(f"尾帧已提取: {output_path}")
            return ToolResult(success=True, data=output_path)
        except Exception as e:
            logger.error(f"尾帧提取失败: {e}")
            return ToolResult(success=False, error=str(e))
