"""Mock 图片生成后端 — 用 FFmpeg 生成本地测试图片，免耗 Token"""

import logging
import os
import subprocess
import tempfile

logger = logging.getLogger(__name__)


class MockImageBackend:
    """Mock 后端：生成带文字标记的纯色测试图片"""

    def __init__(self, config: dict):
        self._ffmpeg = self._find_ffmpeg(config.get("ffmpeg_bin", ""))

    def _find_ffmpeg(self, bin_dir: str) -> str:
        if bin_dir:
            exe = os.path.join(os.path.normpath(bin_dir),
                               "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
            if os.path.exists(exe):
                return exe
        return "ffmpeg"

    async def generate(self, prompt: str, style: str = "anime_character_sheet") -> bytes:
        # Mock: 纯色块标记
        kind = "char" if "三视图" in prompt else "scene" if "场景" in prompt else "img"
        text = kind
        size = "1920x1920"

        # 用不同颜色区分不同用途
        color = "0x3366CC"  # 蓝色默认
        if "三视图" in prompt or "角色" in prompt:
            color = "0x33AA66"  # 绿色=角色卡
        elif "场景" in prompt or "scene" in prompt.lower():
            color = "0xCC6633"  # 橙色=场景

        # FFmpeg 生成纯色+文字图片
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            out_path = tmp.name

        cmd = [
            self._ffmpeg, "-y",
            "-f", "lavfi", "-i",
            f"color=c={color}:size={size}:rate=1:d=1",
            "-vf", f"drawtext=text={text}:fontsize=36:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2",
            "-frames:v", "1", "-update", "1",
            out_path,
        ]

        try:
            subprocess.run(cmd, capture_output=True, check=True, timeout=15)
            with open(out_path, "rb") as f:
                data = f.read()
            logger.info(f"Mock 图片已生成: {len(data)} bytes")
            return data
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)
