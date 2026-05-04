"""AI 动漫短剧管理台 — FastAPI 后端"""

import asyncio
import os
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from ..storage.config import load_settings
from ..storage.db import init_db, close_db, get_cursor
from ..llm.client import init_llm
from ..llm.prompts import load_prompts

app = FastAPI(title="AI 动漫短剧管理台")

settings = load_settings()
_projects_dir = Path(__file__).resolve().parent.parent.parent
_assets = _projects_dir / "assets"


@app.on_event("startup")
async def startup():
    await init_db(settings)
    init_llm(settings, load_prompts())


@app.on_event("shutdown")
async def shutdown():
    await close_db()


# ── 项目列表 ──────────────────────────────────

@app.get("/api/projects")
async def list_projects():
    async with get_cursor() as cur:
        await cur.execute(
            "SELECT id, name, status, created_at FROM projects ORDER BY id DESC"
        )
        rows = await cur.fetchall()
    return [
        {
            "id": r["id"], "name": r["name"], "status": r["status"],
            "created_at": str(r["created_at"])[:19],
        }
        for r in rows
    ]


# ── 项目详情 ──────────────────────────────────

@app.get("/api/projects/{pid}")
async def get_project(pid: int):
    async with get_cursor() as cur:
        await cur.execute("SELECT * FROM projects WHERE id = %s", (pid,))
        proj = await cur.fetchone()
        if not proj:
            return JSONResponse({"error": "not found"}, 404)

        await cur.execute(
            "SELECT * FROM shots WHERE project_id = %s ORDER BY shot_index",
            (pid,),
        )
        shots = await cur.fetchall()

        await cur.execute(
            "SELECT * FROM characters WHERE project_id = %s", (pid,)
        )
        chars = await cur.fetchall()

    return {
        "id": proj["id"],
        "name": proj["name"],
        "status": proj["status"],
        "created_at": str(proj["created_at"])[:19],
        "characters": [
            {"name": c["name"], "description": c["description"],
             "card_image_path": c["card_image_path"], "personality": "",
             "voice_style": ""}
            for c in chars
        ],
        "shots": [
            {
                "index": s["shot_index"], "scene_description": s["scene_description"],
                "status": s["status"], "video_path": s["video_path"],
                "tail_frame_path": s["tail_frame_path"],
                "duration": s.get("duration_seconds", 5.0),
            }
            for s in shots
        ],
    }


# ── 创建项目 ──────────────────────────────────

@app.post("/api/projects")
async def create_project(name: str = Form(...), script: UploadFile = File(...)):
    raw = (await script.read()).decode("utf-8")
    async with get_cursor() as cur:
        await cur.execute(
            "INSERT INTO projects (name, raw_script) VALUES (%s, %s)",
            (name, raw),
        )
        pid = cur.lastrowid
    return {"id": pid, "name": name}


# ── 运行项目 ──────────────────────────────────

_running_tasks: dict[int, asyncio.Task] = {}


@app.post("/api/projects/{pid}/run")
async def run_project(pid: int):
    if pid in _running_tasks:
        return {"status": "already_running"}

    async with get_cursor() as cur:
        await cur.execute("SELECT raw_script FROM projects WHERE id = %s", (pid,))
        row = await cur.fetchone()
    if not row or not row["raw_script"]:
        return JSONResponse({"error": "no script"}, 400)

    await _update_status(pid, "rendering")

    async def _run():
        try:
            from ..agent.director_agent import DirectorAgent
            from ..storage.db import init_db as _init, close_db as _close
            await _init(settings)

            tools = {
                "assets_dir": str(_assets),
                "image_provider": "volcano",
                "video_provider": "volcano",
                "mock_video": settings.mock_video,
                "ffmpeg_bin": settings.ffmpeg_bin,
                "default_subtitle_size": 48,
                "project_id": pid,
                "image_api_key": settings.image_api_key,
                "video_api_key": settings.video_api_key,
                "video_base_url": settings.video_base_url,
            }
            agent = DirectorAgent(tools)
            await agent.run(script=row["raw_script"], project_id=pid)
            await _update_status(pid, "done")
            await _close()
        except Exception as e:
            await _update_status(pid, "failed")
            raise e
        finally:
            _running_tasks.pop(pid, None)

    task = asyncio.create_task(_run())
    _running_tasks[pid] = task
    return {"status": "started"}


async def _update_status(pid: int, status: str):
    async with get_cursor() as cur:
        await cur.execute(
            "UPDATE projects SET status = %s WHERE id = %s", (status, pid)
        )


# ── 资产文件服务 ──────────────────────────────────

@app.get("/api/assets/{path:path}")
async def serve_asset(path: str):
    full = _assets / path
    if full.exists():
        return FileResponse(str(full))
    return JSONResponse({"error": "not found"}, 404)


# ── 静态前端 ──────────────────────────────────

static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")


def main():
    import uvicorn
    uvicorn.run("src.web.server:app", host="0.0.0.0", port=8080, reload=True)


if __name__ == "__main__":
    main()
