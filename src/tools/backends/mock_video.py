"""Mock 视频生成后端 — 用 FFmpeg 生成本地测试视频，免耗 Token"""

import logging
import os
import subprocess
import tempfile

logger = logging.getLogger(__name__)


class MockVideoBackend:
    """Mock 后端：用 FFmpeg 生成带文字标记的测试视频片段"""

    def __init__(self, config: dict):
        self._ffmpeg = self._find_ffmpeg(config.get("ffmpeg_bin", ""))

    def _find_ffmpeg(self, bin_dir: str) -> str:
        if bin_dir:
            exe = os.path.join(bin_dir.rstrip("/\\"), "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
            if os.path.exists(exe):
                return exe
        return "ffmpeg"

    async def generate(
        self,
        prompt: str,
        image_refs: list[str] | None = None,
        first_frame: str | None = None,
        duration: float = 5.0,
        resolution: str = "1080p",
    ) -> bytes:
        size = {"1080p": "1920x1080", "720p": "1280x720"}.get(resolution, "1920x1080")

        # Mock: 只用纯色块，不加中文文字
        text = "mock_video"

        # 如果有参考图，用图片拉伸成视频；否则生成色块+文字
        if first_frame and os.path.exists(first_frame):
            # 用参考图做静态视频
            cmd = [
                self._ffmpeg, "-y",
                "-loop", "1", "-i", first_frame,
                "-vf", f"drawtext=text=ref:fontsize=24:fontcolor=white",
                "-t", str(duration),
                "-s", size,
                "-pix_fmt", "yuv420p",
            ]
        elif image_refs and os.path.exists(image_refs[0]):
            cmd = [
                self._ffmpeg, "-y",
                "-loop", "1", "-i", image_refs[0],
                "-vf", f"drawtext=text=ref:fontsize=24:fontcolor=white",
                "-t", str(duration),
                "-s", size,
                "-pix_fmt", "yuv420p",
            ]
        else:
            # 生成蓝色背景 + 白色文字
            cmd = [
                self._ffmpeg, "-y",
                "-f", "lavfi", "-i",
                f"color=c=0x3366CC:size={size}:rate=24:d={duration}",
                "-vf", f"drawtext=text={text}:fontsize=24:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2",
                "-pix_fmt", "yuv420p",
            ]

        # 输出到临时文件，然后读回
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            out_path = tmp.name

        cmd.append(out_path)
        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=30)
            with open(out_path, "rb") as f:
                data = f.read()
            logger.info(f"Mock 视频已生成: {len(data)} bytes, duration={duration}s")
            return data
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)
