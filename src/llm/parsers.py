import json
import logging
from typing import Any

from ..models import Character, Shot, ShotPromptTemplate, Scene, ScriptAnalysisResult, SubtitleConfig

logger = logging.getLogger(__name__)


def parse_script_analysis(raw_json: str) -> ScriptAnalysisResult:
    """解析 LLM 输出的 JSON 为 ScriptAnalysisResult"""
    if not raw_json.strip():
        raise ValueError("LLM 返回空内容")

    data = _extract_json(raw_json)
    characters = _parse_characters(data.get("characters", []))
    scenes = _parse_scenes(data.get("scenes", []))
    shots = _parse_shots(data.get("shots", []))
    return ScriptAnalysisResult(characters=characters, scenes=scenes, shots=shots)


def _extract_json(raw: str) -> dict[str, Any]:
    import re
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    # 修复常见 LLM JSON 错误
    text = re.sub(r",\s*}", "}", text)
    text = re.sub(r",\s*]", "]", text)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    # 中文引号 → 英文引号（LLM 容易混用）
    text = text.replace("“", '"').replace("”", '"')  # "" → ""
    text = text.replace("‘", "'").replace("’", "'")  # '' → ''
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        return json.loads(text[start:end+1])
    raise ValueError("无法解析 JSON")


def _parse_characters(raw_list: list[dict]) -> list[Character]:
    result = []
    for item in raw_list:
        try:
            result.append(Character(
                name=item.get("name", ""),
                description=item.get("description", ""),
                personality=item.get("personality", ""),
                voice_style=item.get("voice_style", ""),
                prompt=item.get("prompt", ""),
                role_type=item.get("role_type", "supporting"),
            ))
        except Exception as e:
            logger.warning(f"解析角色失败，跳过: {e}")
    return result


def _parse_scenes(raw_list: list[dict]) -> list[Scene]:
    result = []
    for item in raw_list:
        try:
            result.append(Scene(
                name=item.get("name", ""),
                description=item.get("description", ""),
                visual_elements=item.get("visual_elements", ""),
                prompt=item.get("prompt", ""),
            ))
        except Exception as e:
            logger.warning(f"解析场景失败，跳过: {e}")
    return result


def _parse_shots(raw_list: list[dict]) -> list[Shot]:
    result = []
    for item in raw_list:
        try:
            prompt_data = item.get("prompt", {})
            subtitle = prompt_data.get("subtitle_config", {})
            prompt = ShotPromptTemplate(
                camera_movement=prompt_data.get("camera_movement", "固定机位"),
                character_action=prompt_data.get("character_action", ""),
                expression=prompt_data.get("expression", ""),
                dialogue=prompt_data.get("dialogue", ""),
                has_speech=prompt_data.get("has_speech", bool(prompt_data.get("dialogue", "").strip())),
                sound_effects=prompt_data.get("sound_effects", ""),
                subtitle_config=SubtitleConfig(
                    enabled=subtitle.get("enabled", True),
                    position=subtitle.get("position", "bottom_center"),
                    font_size=subtitle.get("font_size", 48),
                ),
            )
            result.append(Shot(
                index=item.get("index", len(result) + 1),
                scene_description=item.get("scene_description", ""),
                scene_name=item.get("scene_name", ""),
                characters_in_shot=item.get("characters_in_shot", []),
                duration_seconds=float(item.get("duration_seconds", 5.0)),
                need_prev_tail_frame=bool(item.get("need_prev_tail_frame", False)),
                prompt=prompt,
            ))
        except Exception as e:
            logger.warning(f"解析分镜失败，跳过: {e}")
    return result
