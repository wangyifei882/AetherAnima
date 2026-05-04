"""Agent 工作流节点 — DirectorAgent + VideoGenAgent"""

from __future__ import annotations

import logging
from pathlib import Path

from .state import DirectorAgentState
from ..models import ShotAssets, ShotStatus, ReviewStatus
from ..tools.script_analyzer import ScriptAnalyzer
from ..tools.image_generator import ImageGenerator
from ..tools.video_generator import VideoGenerator
from ..tools.frame_extractor import FrameExtractor
from ..utils.file_utils import shot_video_path, shot_tail_frame_path, ensure_dir
from ..utils.validators import validate_script_analysis

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════
# DirectorAgent 节点
# ═══════════════════════════════════════════════

async def parse_script_node(state: DirectorAgentState) -> dict:
    logger.info("[Director] parse_script")

    analyzer = ScriptAnalyzer()
    result = await analyzer.execute(script=state.raw_script)

    if not result.success:
        return {"raw_script": state.raw_script}

    analysis = result.data
    state.characters = analysis.characters
    state.scenes = analysis.scenes
    state.shots = analysis.shots

    # 持久化
    try:
        from ..storage.repositories import save_character, save_shot
        for char in state.characters:
            await save_character(state.project_id, char)
        for shot in state.shots:
            await save_shot(state.project_id, shot)
        logger.info(f"已保存 {len(state.characters)} 角色, {len(state.scenes)} 场景, {len(state.shots)} 分镜")
    except Exception as e:
        logger.warning(f"DB 持久化失败（非阻塞）: {e}")

    issues = validate_script_analysis(analysis)
    for issue in issues:
        if issue.startswith("[ERROR]"):
            logger.error(issue)
        else:
            logger.warning(issue)

    return {
        "characters": state.characters,
        "scenes": state.scenes,
        "shots": state.shots,
    }


async def gen_char_cards_node(state: DirectorAgentState) -> dict:
    logger.info("[Director] gen_char_cards")

    tools_config = state.tools_config
    if not tools_config:
        return {}

    cards: dict[str, str] = {}
    generator = ImageGenerator(tools_config)

    for char in state.characters:
        if char.has_card():
            cards[char.name] = char.card_image_path
            continue

        # 生图 prompt = 角色名 + 外貌 + Q版三视图
        img_prompt = char.prompt or (
            f"{char.name}，{char.description}，{char.personality}，Q版动漫角色，三视图（正面、侧面、背面）"
        )
        result = await generator.execute(prompt=img_prompt, character_name=char.name)
        if result.success:
            cards[char.name] = result.data
            char.card_image_path = result.data
        else:
            logger.error(f"角色 [{char.name}] 卡片生成失败")

    return {"character_cards": cards, "characters": state.characters}


async def gen_scene_images_node(state: DirectorAgentState) -> dict:
    logger.info("[Director] gen_scene_images")

    tools_config = state.tools_config
    if not tools_config:
        return {}

    assets_dir = tools_config.get("assets_dir", "./assets")
    images: dict[str, str] = {}
    generator = ImageGenerator(tools_config)

    for scene in state.scenes:
        if scene.has_image():
            images[scene.name] = scene.image_path
            continue

        from ..utils.file_utils import scene_image_path
        out = scene_image_path(assets_dir, scene.name, project_id=state.project_id)
        img_prompt = scene.prompt or f"{scene.name}，{scene.visual_elements}，动漫场景，16:9，高清"
        result = await generator.execute(prompt=img_prompt, character_name=f"scene_{scene.name}", output_path=out)
        if result.success:
            images[scene.name] = result.data
            scene.image_path = result.data
            logger.info(f"场景图已生成: {scene.name}")
        else:
            logger.error(f"场景 [{scene.name}] 图片生成失败")

    return {"scene_images": images, "scenes": state.scenes}


async def human_review_node(state: DirectorAgentState) -> dict:
    logger.info("[Director] human_review — 自动通过")
    return {"review_status": ReviewStatus.APPROVED.value}


# ═══════════════════════════════════════════════
# VideoGenAgent 节点
# ═══════════════════════════════════════════════

async def video_render_node(state: DirectorAgentState) -> dict:
    """视频生成 Agent — LLM 判断参考图 → 组装 Prompt → 生成视频"""
    idx = state.current_shot_index

    if idx >= len(state.shots):
        return {"current_shot_index": idx}

    shot = state.shots[idx]
    tools_config = state.tools_config
    if not tools_config:
        return {}

    logger.info(f"[VideoGen] shot {shot.index}/{len(state.shots)} — {shot.scene_description[:40]}")

    assets_dir = tools_config.get("assets_dir", "./assets")
    video_gen = VideoGenerator(tools_config)
    frame_ext = FrameExtractor(ffmpeg_bin=tools_config.get("ffmpeg_bin", ""))

    video_path = shot_video_path(assets_dir, shot.index, project_id=state.project_id)
    tail_path = shot_tail_frame_path(assets_dir, shot.index, project_id=state.project_id)

    # ── 1. LLM 决定参考图 + 组装 prompt ──
    ref_paths, video_prompt, ref_names = await _llm_pick_refs(state, shot)

    # ── 2. 决定是否需要尾帧（先判断，再统一标注）──
    first_frame_ref = None
    if shot.need_prev_tail_frame and state.last_frame_path:
        first_frame_ref = state.last_frame_path
        ref_paths.append(first_frame_ref)
        ref_names.append("前一帧尾帧(起点画面)")

    # 统一标注：每张参考图在 prompt 里写明身份
    if ref_names:
        labels = ", ".join(
            f"图{i+1}={n}" for i, n in enumerate(ref_names)
        )
        video_prompt = f"{video_prompt}\n参考图说明：{labels}。"

    # ── 3. 生成视频 ──
    video_result = await video_gen.execute(
        prompt=video_prompt,
        output_path=video_path,
        character_refs=ref_paths,
        first_frame_ref=first_frame_ref,
        duration=shot.duration_seconds,
    )

    if not video_result.success:
        shot.status = ShotStatus.FAILED
        logger.error(f"分镜 {shot.index} 渲染失败: {video_result.error}")
        state.current_shot_index = idx + 1
        try:
            from ..storage.repositories import update_shot_status
            await update_shot_status(state.project_id, shot.index, ShotStatus.FAILED, video_result.error or "")
        except Exception:
            pass
        return {"current_shot_index": state.current_shot_index, "shots": state.shots}

    # ── 4. 提取尾帧 ──
    tail_result = await frame_ext.execute(video_path=video_path, output_path=tail_path)
    tail_frame = tail_result.data if tail_result.success else None

    # ── 5. 更新状态 ──
    state.shot_assets[idx] = ShotAssets(
        video_path=video_path,
        tail_frame_path=tail_frame,
    )
    state.last_frame_path = tail_frame
    state.current_shot_index = idx + 1
    shot.status = ShotStatus.SUCCESS

    # 持久化
    try:
        from ..storage.repositories import update_shot_assets
        await update_shot_assets(state.project_id, shot.index, video_path, None, tail_frame)
    except Exception:
        pass

    return {
        "current_shot_index": state.current_shot_index,
        "last_frame_path": state.last_frame_path,
        "shot_assets": state.shot_assets,
        "shots": state.shots,
    }


async def _llm_pick_refs(state: DirectorAgentState, shot) -> tuple[list[str], str, list[str]]:
    """调用 LLM 判断该分镜应该用哪些参考图 + 组装视频 prompt
    返回: (ref_paths, video_prompt, ref_names)
    """
    from ..llm.client import chat_completion
    from ..llm.prompts import VIDEO_AGENT_SYSTEM

    # 构建角色库和场景库信息
    char_info = "\n".join(
        f"  - {c.name}: 外貌={c.description}, 性格={c.personality}, 音色={c.voice_style}"
        for c in state.characters
    )
    scene_info = "\n".join(
        f"  - {s.name}: {s.visual_elements}"
        for s in state.scenes
    )

    system_prompt = VIDEO_AGENT_SYSTEM.format(
        character_info=char_info or "无",
        scene_info=scene_info or "无",
        scene_description=shot.scene_description,
        characters_in_shot=", ".join(shot.characters_in_shot),
        action=shot.prompt.character_action,
        has_tail_frame="有" if state.last_frame_path else "无",
    )

    user_msg = (
        f"分镜 {shot.index}, 场景: {shot.scene_name}\n"
        f"画面: {shot.scene_description}\n"
        f"运镜: {shot.prompt.camera_movement}\n"
        f"动作: {shot.prompt.character_action}\n"
        f"表情: {shot.prompt.expression}\n"
        f"台词: {shot.prompt.dialogue or '无'}"
    )

    try:
        raw = await chat_completion(
            system_prompt=system_prompt,
            user_message=user_msg,
            response_json=True,
        )
        data = __import__('json').loads(raw)
        selected = data.get("selected_refs", [])
        video_prompt = data.get("video_prompt", _fallback_video_prompt(shot))

        # 把选中的角色/场景名映射到实际文件路径
        ref_paths: list[str] = []
        for name in selected:
            if name in state.character_cards:
                ref_paths.append(state.character_cards[name])
            elif name in state.scene_images:
                ref_paths.append(state.scene_images[name])
            elif name in {c.name for c in state.characters}:
                card = state.character_cards.get(name)
                if card:
                    ref_paths.append(card)

        logger.info(f"[VideoGen] shot {shot.index}: LLM 选择 {len(ref_paths)} 参考图 → {selected}")
        return ref_paths, video_prompt, selected

    except Exception as e:
        logger.warning(f"[VideoGen] LLM 选参考图失败 ({e})，使用回退方案")
        names = shot.characters_in_shot.copy()
        ref_paths = [
            state.character_cards[name]
            for name in names
            if name in state.character_cards
        ]
        return ref_paths, _fallback_video_prompt(shot), names


def _fallback_video_prompt(shot) -> str:
    """回退方案：手动拼接六要素 prompt"""
    p = shot.prompt
    parts = [
        f"运镜：{p.camera_movement}",
        f"动作：{p.character_action}" if p.character_action else "",
        f"表情：{p.expression}" if p.expression else "",
        f"台词：{p.dialogue}" if p.dialogue else "",
        f"音效：{p.sound_effects}" if p.sound_effects else "",
    ]
    return "。".join(part for part in parts if part) + "。"


# ═══════════════════════════════════════════════
# 合成节点
# ═══════════════════════════════════════════════

async def compose_final_node(state: DirectorAgentState) -> dict:
    logger.info("[Compose] compose_final")

    tools_config = state.tools_config
    if not tools_config:
        return {}

    # 失败分镜统计
    failed_indices = [s.index for s in state.shots if s.status == ShotStatus.FAILED]
    if failed_indices:
        logger.warning(f"共 {len(failed_indices)} 个分镜失败: {failed_indices}。仅合成成功分镜。")

    video_paths = []
    for idx in sorted(state.shot_assets.keys()):
        shot = state.shots[idx] if idx < len(state.shots) else None
        if shot and shot.status == ShotStatus.FAILED:
            continue
        asset = state.shot_assets[idx]
        if asset.video_path:
            video_paths.append(asset.video_path)

    if not video_paths:
        return {"output_video_path": ""}

    # 生成 SRT 字幕
    subtitle_srt_path = None
    from ..utils.srt_writer import write_srt_file
    assets_dir = tools_config.get("assets_dir", "./assets")
    srt_path = f"{assets_dir}/output/subtitles.srt"
    subtitle_srt_path = write_srt_file(state.shots, srt_path)

    subtitle_style = {
        "font_size": tools_config.get("default_subtitle_size", 48),
        "font_color": "#FFFFFF",
        "outline_color": "#000000",
        "outline_width": 2,
    }

    from ..tools.video_compositor import VideoCompositor
    compositor = VideoCompositor(tools_config)

    result = await compositor.execute(
        video_paths=video_paths,
        audio_paths=[],           # 无配音
        subtitle_srt=subtitle_srt_path,
        sound_effects=[],         # 无音效文件
        subtitle_style=subtitle_style,
    )

    output_path = result.data if result.success else ""
    return {"output_video_path": output_path}
