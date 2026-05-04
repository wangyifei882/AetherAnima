import logging
import os
import subprocess
import tempfile
from pathlib import Path

from .base_tool import BaseTool, ToolResult
from ..utils.file_utils import output_video_path, ensure_dir

logger = logging.getLogger(__name__)


class VideoCompositor(BaseTool):
    name = "video_compositor"
    description = "音画同步拼接 + 音效嵌入 + 字幕烧录，输出最终 mp4"

    def __init__(self, config: dict):
        self._config = config
        ffmpeg_bin = config.get("ffmpeg_bin", "")
        logger.info(f"VideoCompositor init: ffmpeg_bin={ffmpeg_bin!r}")
        self._ffmpeg = self._find_ffmpeg(ffmpeg_bin or config.get("ffmpeg_path", ""))
        logger.info(f"VideoCompositor ffmpeg={self._ffmpeg!r}")

    def _find_ffmpeg(self, bin_dir: str) -> str:
        if bin_dir:
            exe = os.path.normpath(os.path.join(bin_dir, "ffmpeg.exe" if os.name == "nt" else "ffmpeg"))
            if os.path.exists(exe):
                return exe
        return "ffmpeg"

    def _ffprobe(self) -> str:
        if self._ffmpeg != "ffmpeg":
            bin_dir = os.path.dirname(self._ffmpeg)
            exe = os.path.join(bin_dir, "ffprobe.exe" if os.name == "nt" else "ffprobe")
            if os.path.exists(exe):
                return exe
        return "ffprobe"

    async def execute(
        self,
        video_paths: list[str],
        audio_paths: list[tuple[int, str]],       # (shot_index, audio_path)
        subtitle_srt: str | None = None,
        sound_effects: list[tuple[str, float]] | None = None,
        subtitle_style: dict | None = None,
    ) -> ToolResult:
        """主入口

        Args:
            video_paths: 按分镜顺序排列的视频文件路径列表
            audio_paths: (shot_index, audio_path) 配音文件列表，shot_index 用于计算时间偏移
            subtitle_srt: SRT 字幕文件路径（可选）
            sound_effects: (sfx_path, time_offset_seconds) 音效列表（可选）
            subtitle_style: 字幕样式 dict {font_size, font_color, outline_color, position}
        """
        if not video_paths:
            return ToolResult(success=False, error="无视频文件")

        try:
            assets_dir = self._config.get("assets_dir", "./assets")
            output = output_video_path(assets_dir, project_id=self._config.get("project_id", 0))
            ensure_dir(str(Path(output).parent))

            # 获取每个视频的时长
            durations = [self._get_video_duration(vp) for vp in video_paths]

            # 构建 FFmpeg filter graph
            concat_file = self._write_concat_file(video_paths)
            filter_graph, output_labels = self._build_filter_graph(
                num_videos=len(video_paths),
                num_audios=len(audio_paths),
                num_sfxs=len(sound_effects or []),
                durations=durations,
                audio_offsets=[self._audio_offset_for_shot(si, durations, video_paths) for si, _ in audio_paths],
                sfx_offsets=[offset for _, offset in (sound_effects or [])],
                subtitle_srt=subtitle_srt,
                subtitle_style=subtitle_style,
            )

            # 构建 FFmpeg 命令
            cmd = [self._ffmpeg, "-y"]

            # 视频输入（通过 concat demuxer）
            cmd.extend(["-f", "concat", "-safe", "0", "-i", concat_file])

            # 音频输入
            for _, ap in audio_paths:
                if ap and os.path.exists(ap):
                    cmd.extend(["-i", ap])

            # 音效输入
            for sfx_path, _ in (sound_effects or []):
                if sfx_path and os.path.exists(sfx_path):
                    cmd.extend(["-i", sfx_path])

            # filter graph
            cmd.extend(["-filter_complex", filter_graph])

            # 输出映射
            for label, codec in output_labels:
                cmd.extend(["-map", f"[{label}]"])
                if codec:
                    cmd.extend(codec)

            cmd.append(output)

            logger.info(f"FFmpeg 合成命令: {' '.join(cmd[:20])}...")
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode != 0:
                stderr = result.stderr or ""
                logger.error(f"FFmpeg 合成失败:\n{stderr[-500:]}")
                return ToolResult(success=False, error=stderr[-200:])

            logger.info(f"最终视频已合成: {output}")
            return ToolResult(success=True, data=output)

        except Exception as e:
            logger.error(f"视频合成失败: {e}")
            return ToolResult(success=False, error=str(e))

    # ── 内部辅助 ──────────────────────────────────────

    def _write_concat_file(self, paths: list[str]) -> str:
        """写入 FFmpeg concat demuxer 文件列表"""
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8")
        for p in paths:
            abs_path = os.path.abspath(p).replace("\\", "/")
            tmp.write(f"file '{abs_path}'\n")
        tmp.close()
        return tmp.name

    def _audio_offset_for_shot(self, shot_index: int, durations: list[float], video_paths: list[str]) -> float:
        """计算某个 shot_index 对应的音频在时间轴上的偏移量（秒）"""
        # shot_index 从 1 开始，durations 按视频顺序排列
        offset = sum(durations[:shot_index - 1]) if shot_index > 1 else 0.0
        return offset

    def _build_filter_graph(
        self,
        num_videos: int,
        num_audios: int,
        num_sfxs: int,
        durations: list[float],
        audio_offsets: list[float],
        sfx_offsets: list[float],
        subtitle_srt: str | None,
        subtitle_style: dict | None,
    ) -> tuple[str, list[tuple[str, list[str] | None]]]:
        """构建 FFmpeg filter_complex 字符串，返回 (filter_graph, output_label_list)"""

        parts: list[str] = []
        audio_labels: list[str] = []
        output_labels: list[tuple[str, list[str] | None]] = []

        # ── 1. 视频链: concat → 可选字幕烧录 → [vout] ──
        parts.append(f"[0:v]setpts=PTS-STARTPTS[vc]")
        if subtitle_srt and os.path.exists(subtitle_srt):
            style = subtitle_style or {}
            font_size = style.get("font_size", self._config.get("default_subtitle_size", 48))
            font_color = style.get("font_color", "white")
            outline_color = style.get("outline_color", "black")
            outline_w = style.get("outline_width", 2)
            # FFmpeg subtitles: Windows 盘符 : 转义为 \:（如 D\:/path）
            abs_srt = os.path.abspath(subtitle_srt).replace("\\", "/").replace(":", "\\:")
            parts.append(
                f"[vc]subtitles='{abs_srt}':"
                f"force_style='FontSize={font_size},PrimaryColour=&H{_color_to_hex(font_color)},"
                f"OutlineColour=&H{_color_to_hex(outline_color)},Outline={outline_w},"
                f"Alignment=2'[vout]"
            )
        else:
            parts.append("[vc]null[vout]")
        output_labels.append(("vout", ["-c:v", "libx264", "-preset", "medium"]))

        # ── 2. 音频链: TTS 配音 + 音效混音 ──
        total_audio_inputs = num_audios + num_sfxs
        if total_audio_inputs == 0:
            # 没有音频 → 生成静默音轨，避免 [0:a] 引用不存在的流
            total_duration = sum(durations)
            parts.append(f"aevalsrc=0:duration={total_duration}:sample_rate=44100[aout]")
            output_labels.append(("aout", ["-c:a", "aac", "-b:a", "192k"]))
            return ";".join(parts), output_labels

        # 每个 TTS 音频添加延迟
        for i in range(num_audios):
            delay_ms = int(audio_offsets[i] * 1000) if i < len(audio_offsets) else 0
            # 输入索引: video(0) + audio(1..N) + sfx(N+1..)
            input_idx = 1 + i
            label = f"a{i}"
            parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms}[{label}]")
            audio_labels.append(label)

        # 每个音效添加延迟
        for j, (offset, label) in enumerate(((sfx_offsets[k], f"s{k}") for k in range(num_sfxs))):
            delay_ms = int(offset * 1000) if j < len(sfx_offsets) else 0
            input_idx = 1 + num_audios + j
            parts.append(f"[{input_idx}:a]adelay={delay_ms}|{delay_ms}[{label}]")
            audio_labels.append(label)

        # 混音所有音频
        if audio_labels:
            mix_inputs = "".join(f"[{l}]" for l in audio_labels)
            # 取最长 duration 作为混合输出长度
            total_duration = sum(durations)
            parts.append(f"{mix_inputs}amix=inputs={len(audio_labels)}:duration=longest[aout]")
            output_labels.append(("aout", ["-c:a", "aac", "-b:a", "192k"]))

        return ";".join(parts), output_labels


    def _get_video_duration(self, video_path: str) -> float:
        """用 ffprobe 获取视频时长（秒）"""
        try:
            result = subprocess.run(
                [self._ffprobe(), "-v", "error", "-show_entries",
                 "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
                 video_path],
                capture_output=True, text=True, timeout=10,
            )
            return float(result.stdout.strip())
        except (ValueError, subprocess.TimeoutExpired, FileNotFoundError):
            return 5.0


def _color_to_hex(color_name: str) -> str:
    """将颜色名转换为 ASS/SSA 十六进制 ABGR 格式"""
    mapping = {
        "white": "FFFFFF",
        "black": "000000",
        "red": "0000FF",
        "green": "00FF00",
        "blue": "FF0000",
        "yellow": "00FFFF",
        "cyan": "FFFF00",
    }
    color_name = color_name.strip("#").lower()
    if color_name in mapping:
        return mapping[color_name]
    if len(color_name) == 6:
        # RGB → ASS ABGR (swap endian: RRGGBB → BBGGRR, ASS uses reversed byte order...)
        # Actually ASS uses &HBGR, so RRGGBB → BBGGRR
        return color_name[4:6] + color_name[2:4] + color_name[0:2]
    return "FFFFFF"
