import shutil
from pathlib import Path

from ..models import ScriptAnalysisResult


def validate_script_analysis(result: ScriptAnalysisResult) -> list[str]:
    """校验剧本分析结果，返回警告/错误列表"""
    issues: list[str] = []

    if not result.characters:
        issues.append("[ERROR] 未检测到任何角色")
    if not result.shots:
        issues.append("[ERROR] 未生成任何分镜")
    if len(result.shots) > 30:
        issues.append(f"[WARN] 分镜数量 {len(result.shots)} 超过 30 个")

    # 检查分镜索引连续性
    indices = [s.index for s in result.shots]
    expected = list(range(1, len(result.shots) + 1))
    if indices != expected:
        issues.append("[WARN] 分镜索引不连续")

    # 检查出场角色在角色列表里
    known_names = {c.name for c in result.characters}
    for shot in result.shots:
        for name in shot.characters_in_shot:
            if name not in known_names:
                issues.append(f"[WARN] 分镜 {shot.index} 角色 '{name}' 不在角色列表")

    # 检查场景关联
    known_scenes = {s.name for s in result.scenes}
    for shot in result.shots:
        if shot.scene_name and shot.scene_name not in known_scenes:
            issues.append(f"[WARN] 分镜 {shot.index} 场景 '{shot.scene_name}' 不在场景列表")

    # 检查首帧 need_prev_tail_frame
    if result.shots and result.shots[0].need_prev_tail_frame:
        issues.append("[WARN] 首个分镜不应标记 need_prev_tail_frame，已自动修正")
        result.shots[0].need_prev_tail_frame = False

    return issues


def check_disk_space(required_gb: float = 5.0) -> bool:
    usage = shutil.disk_usage(Path.cwd())
    free_gb = usage.free / (1024**3)
    return free_gb >= required_gb
