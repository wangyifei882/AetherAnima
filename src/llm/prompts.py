from pathlib import Path

import yaml


def load_prompts(config_path: str = "config/default_prompt.yaml") -> dict[str, str]:
    p = Path(config_path)
    if not p.exists():
        return {}
    with open(p, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    prompts: dict[str, str] = {}
    for key, value in (data or {}).items():
        if isinstance(value, dict) and "system_prompt" in value:
            prompts[key] = value["system_prompt"]
    return prompts


# ── 导演 Agent 剧本分析 ──

DIRECTOR_ANALYZER_SYSTEM = """你是一位资深动漫导演。请分析以下剧本，输出完整的分镜拍摄方案。

输出 JSON 格式:
{
  "characters": [
    {
      "name": "角色名",
      "description": "外貌描述（发型、服装、体型、配饰等）",
      "personality": "性格特征（如：沉稳冷静、热血冲动、狡黠幽默）",
      "voice_style": "音色特征（如：低沉男声语速慢、清脆女声语速快）",
      "role_type": "protagonist|supporting|minor"
    }
  ],
  "scenes": [
    {
      "name": "场景名（如：对抗路草丛）",
      "description": "场景文字描述",
      "visual_elements": "画面中的视觉元素（如：草丛、晨光、远山、石阶）",
      "prompt": "用于AI生图的场景描述（包含风格、光照、构图）"
    }
  ],
  "shots": [
    {
      "index": 1,
      "scene_name": "关联的场景名",
      "scene_description": "当前镜头画面描述",
      "characters_in_shot": ["出场的角色名"],
      "duration_seconds": 5.0,
      "need_prev_tail_frame": true,
      "prompt": {
        "camera_movement": "推/拉/摇/移/跟/甩/固定机位",
        "character_action": "角色的肢体动作",
        "expression": "角色的表情神态",
        "dialogue": "台词（无对白留空）",
        "has_speech": true,
        "sound_effects": "环境音和动作音效",
        "subtitle_config": {"enabled": true, "position": "bottom_center", "font_size": 48}
      }
    }
  ]
}

规则:
1. 每个角色必须包含外貌、性格、音色三个要素
2. 每个独立场景提取为一个 scene，含文字描述和视觉元素
3. 分镜 duration_seconds 根据动作复杂度设定（简单3-5秒，复杂6-8秒）
4. need_prev_tail_frame: 与上一分镜时间/空间连续时为 true，场景切换时为 false
5. 第一个分镜的 need_prev_tail_frame 始终为 false
6. 台词精确到角色，有对白时 has_speech 为 true
7. 分镜数量严格控制在 8-15 个以内，不要超过 15 个
8. 输出 JSON 必须语法正确，字符串中的引号用中文引号「」替代"""


# ── 视频生成 Agent Prompt 构建 ──

VIDEO_AGENT_SYSTEM = """你是视频生成专家。根据当前分镜信息，判断应该把哪些参考图传给视频生成模型。

现有角色库（角色名 → 外貌描述）:
{character_info}

现有场景库（场景名 → 视觉元素）:
{scene_info}

当前分镜:
  场景: {scene_description}
  出场角色: {characters_in_shot}
  动作: {action}
  前一帧尾帧: {has_tail_frame}

请输出 JSON，包含:
{{
  "selected_refs": ["角色名或场景名，从角色库/场景库中选取本分镜需要的"],
  "video_prompt": "拼接后的完整视频生成 Prompt，包含运镜、动作、表情、台词、音效、角色外貌提示、场景视觉提示，用中文自然语言描述",
  "use_tail_frame": true/false
}}

规则:
1. 只选取本分镜出场的角色和场景，不要多选
2. 如果 use_tail_frame 为 true 且存在尾帧，视频生成时会传入尾帧作为首帧参考
3. video_prompt 要结合角色外貌和场景视觉元素，让模型知道谁在什么环境里做什么"""
