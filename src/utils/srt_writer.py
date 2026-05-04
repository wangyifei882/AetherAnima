"""SRT 字幕文件生成器"""

from __future__ import annotations

from ..models import Shot


def _format_srt_time(seconds: float) -> str:
    """将秒数转换为 SRT 时间戳格式 HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def generate_srt(shots: list[Shot], default_duration: float = 5.0) -> str:
    """根据分镜列表生成 SRT 字幕内容

    每个分镜的台词（shot.prompt.dialogue）按其在时间轴上的位置生成一条字幕条目。
    时间轴基于每个分镜的 estimated_duration 累加计算。
    """
    lines: list[str] = []
    cumulative_time = 0.0
    index = 1

    for shot in sorted(shots, key=lambda s: s.index):
        duration = shot.duration_seconds if shot.duration_seconds > 0 else default_duration
        dialogue = shot.prompt.dialogue.strip()

        if dialogue:
            start = cumulative_time
            end = cumulative_time + duration
            lines.append(str(index))
            lines.append(f"{_format_srt_time(start)} --> {_format_srt_time(end)}")
            lines.append(dialogue)
            lines.append("")
            index += 1

        cumulative_time += duration

    return "\n".join(lines)


def write_srt_file(shots: list[Shot], output_path: str, default_duration: float = 5.0) -> str:
    """生成 SRT 字幕文件并写入磁盘，返回文件路径"""
    import os
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    content = generate_srt(shots, default_duration)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    return output_path
