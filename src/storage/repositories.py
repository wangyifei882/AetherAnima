from __future__ import annotations

import json
import logging
from typing import Optional

from ..models import Character, Shot, ShotPromptTemplate, ShotStatus, ProjectStatus, SubtitleConfig
from .db import get_cursor

logger = logging.getLogger(__name__)


# ─── 项目 ──────────────────────────────────────────

async def create_project(name: str, raw_script: str) -> int:
    async with get_cursor() as cur:
        await cur.execute(
            "INSERT INTO projects (name, raw_script, status) VALUES (%s, %s, %s)",
            (name, raw_script, ProjectStatus.DRAFT.value),
        )
        return cur.lastrowid


async def update_project_status(project_id: int, status: ProjectStatus):
    async with get_cursor() as cur:
        await cur.execute(
            "UPDATE projects SET status = %s, updated_at = NOW() WHERE id = %s",
            (status.value, project_id),
        )


async def get_project(project_id: int) -> Optional[dict]:
    async with get_cursor() as cur:
        await cur.execute("SELECT * FROM projects WHERE id = %s", (project_id,))
        return await cur.fetchone()


# ─── 角色 ──────────────────────────────────────────

async def save_character(project_id: int, char: Character):
    async with get_cursor() as cur:
        await cur.execute(
            "INSERT INTO characters (project_id, name, description, prompt, role_type, card_image_path) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (project_id, char.name, char.description, char.prompt, char.role_type, char.card_image_path),
        )


async def update_character_card(name: str, project_id: int, card_path: str):
    async with get_cursor() as cur:
        await cur.execute(
            "UPDATE characters SET card_image_path = %s WHERE project_id = %s AND name = %s",
            (card_path, project_id, name),
        )


async def update_character_voice(name: str, project_id: int, voice_id: str):
    async with get_cursor() as cur:
        await cur.execute(
            "UPDATE characters SET voice_id = %s WHERE project_id = %s AND name = %s",
            (voice_id, project_id, name),
        )


async def get_characters(project_id: int) -> list[dict]:
    async with get_cursor() as cur:
        await cur.execute("SELECT * FROM characters WHERE project_id = %s", (project_id,))
        return await cur.fetchall()


async def get_character_card_path(project_id: int, name: str) -> Optional[str]:
    async with get_cursor() as cur:
        await cur.execute(
            "SELECT card_image_path FROM characters WHERE project_id = %s AND name = %s",
            (project_id, name),
        )
        row = await cur.fetchone()
        return row["card_image_path"] if row else None


# ─── 分镜 ──────────────────────────────────────────

async def save_shot(project_id: int, shot: Shot):
    async with get_cursor() as cur:
        await cur.execute(
            "INSERT INTO shots (project_id, shot_index, scene_description, characters_json, prompt_json, status) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (
                project_id,
                shot.index,
                shot.scene_description,
                json.dumps(shot.characters_in_shot, ensure_ascii=False),
                shot.prompt.model_dump_json(),
                shot.status.value,
            ),
        )


async def update_shot_assets(
    project_id: int,
    shot_index: int,
    video_path: str,
    audio_path: str | None,
    tail_frame_path: str | None,
):
    async with get_cursor() as cur:
        await cur.execute(
            "UPDATE shots SET video_path = %s, audio_path = %s, tail_frame_path = %s, "
            "status = %s WHERE project_id = %s AND shot_index = %s",
            (video_path, audio_path, tail_frame_path, ShotStatus.SUCCESS.value, project_id, shot_index),
        )


async def update_shot_status(project_id: int, shot_index: int, status: ShotStatus, error_message: str = ""):
    async with get_cursor() as cur:
        await cur.execute(
            "UPDATE shots SET status = %s, error_message = %s WHERE project_id = %s AND shot_index = %s",
            (status.value, error_message, project_id, shot_index),
        )


async def get_shots(project_id: int) -> list[dict]:
    async with get_cursor() as cur:
        await cur.execute(
            "SELECT * FROM shots WHERE project_id = %s ORDER BY shot_index ASC",
            (project_id,),
        )
        return await cur.fetchall()


async def get_shot_tail_frame(project_id: int, shot_index: int) -> Optional[str]:
    async with get_cursor() as cur:
        await cur.execute(
            "SELECT tail_frame_path FROM shots WHERE project_id = %s AND shot_index = %s",
            (project_id, shot_index),
        )
        row = await cur.fetchone()
        return row["tail_frame_path"] if row else None


# ─── API 调用日志 ──────────────────────────────────

async def log_api_call(
    project_id: int,
    tool_name: str,
    shot_index: int | None,
    input_summary: str,
    success: bool,
    error_message: str,
    duration_ms: int,
    retry_count: int,
):
    async with get_cursor() as cur:
        await cur.execute(
            "INSERT INTO api_call_log (project_id, tool_name, shot_index, input_summary, "
            "success, error_message, duration_ms, retry_count) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (project_id, tool_name, shot_index, input_summary, int(success), error_message, duration_ms, retry_count),
        )
