from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(name="aidongman", help="AI 动漫短剧自动化生成工作流引擎")
console = Console(force_terminal=True)
# Force UTF-8 on Windows to avoid GBK emoji errors
import sys
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@app.command()
def create(name: str = typer.Option(..., "--name", "-n", help="项目名称"),
           script: str = typer.Option(..., "--script", "-s", help="剧本文件路径")):
    """创建新项目，加载剧本文件"""
    from ..storage.config import load_settings  # lazy import, 减少启动时间
    settings = load_settings()
    from ..storage.db import init_db, close_db  # lazy import

    script_path = Path(script)
    if not script_path.exists():
        console.print(f"[red]剧本文件不存在: {script}[/red]")
        raise typer.Exit(1)

    raw = script_path.read_text(encoding="utf-8")

    async def _create():
        await init_db(settings)
        from ..storage.repositories import create_project
        pid = await create_project(name, raw)
        await close_db()
        return pid

    pid = asyncio.run(_create())
    console.print(f"[green]项目已创建[/green] id={pid} name={name}")


def _build_tools_config(settings) -> dict:
    """从 Settings 对象构建 DirectorAgent 所需的 tools_config 字典"""
    return {
        "assets_dir": settings.assets_dir,
        "chars_dir": settings.chars_dir,
        "shots_dir": settings.shots_dir,
        "audio_dir": settings.audio_dir,
        "output_dir": settings.output_dir,
        "image_provider": settings.image_provider,
        "image_api_key": settings.image_api_key,
        "video_provider": settings.video_provider,
        "video_api_key": settings.video_api_key,
        "video_base_url": settings.video_base_url,
        "mock_video": settings.mock_video,
        "video_endpoint_id": settings.video_endpoint_id,
        "ffmpeg_bin": settings.ffmpeg_bin,
        "sfx_local_library_path": settings.sfx_local_library_path,
        "default_subtitle_size": settings.default_subtitle_size,
        "default_subtitle_font": settings.default_subtitle_font,
        "default_subtitle_position": settings.default_subtitle_position,
    }


@app.command()
def run(project: int = typer.Option(..., "--project", "-p", help="项目 ID")):
    """运行完整工作流"""
    from ..storage.config import load_settings, Settings
    settings = load_settings()

    async def _run():
        from ..storage.db import init_db, close_db
        from ..storage.repositories import get_project, update_project_status
        from ..llm.client import init_llm
        from ..llm.prompts import load_prompts
        from ..agent.director_agent import DirectorAgent
        from ..models.enums import ProjectStatus

        await init_db(settings)

        proj = await get_project(project)
        if not proj:
            console.print(f"[red]项目不存在: {project}[/red]")
            await close_db()
            return

        script = proj.get("raw_script", "")
        if not script.strip():
            console.print("[red]剧本内容为空，无法运行[/red]")
            await close_db()
            return

        # 初始化 LLM
        prompts = load_prompts()
        init_llm(settings, prompts)

        # 更新状态
        await update_project_status(project, ProjectStatus.RENDERING)

        # 构建 Agent 并运行
        tools_config = _build_tools_config(settings)
        agent = DirectorAgent(tools_config)

        with console.status(f"[bold green]AI 导演工作中... (project={project})[/bold green]"):
            output_path = await agent.run(script=script, project_id=project)

        if output_path:
            await update_project_status(project, ProjectStatus.DONE)
            console.print(f"[green]✅ 视频已生成: {output_path}[/green]")
        else:
            await update_project_status(project, ProjectStatus.FAILED)
            console.print("[red]❌ 工作流完成但未生成输出文件[/red]")

        await close_db()

    asyncio.run(_run())


@app.command()
def resume(project: int = typer.Option(..., "--project", "-p", help="项目 ID")):
    """从断点恢复执行"""
    from ..storage.config import load_settings
    settings = load_settings()

    async def _resume():
        from ..storage.db import init_db, close_db
        from ..storage.repositories import get_project, update_project_status
        from ..llm.client import init_llm
        from ..llm.prompts import load_prompts
        from ..agent.director_agent import DirectorAgent
        from ..models.enums import ProjectStatus

        await init_db(settings)

        proj = await get_project(project)
        if not proj:
            console.print(f"[red]项目不存在: {project}[/red]")
            await close_db()
            return

        prompts = load_prompts()
        init_llm(settings, prompts)

        tools_config = _build_tools_config(settings)
        agent = DirectorAgent(tools_config)

        with console.status(f"[bold green]从断点恢复中... (project={project})[/bold green]"):
            output_path = await agent.resume(project_id=project)

        if output_path:
            await update_project_status(project, ProjectStatus.DONE)
            console.print(f"[green]✅ 视频已生成: {output_path}[/green]")
        else:
            console.print("[red]❌ 恢复执行未产生输出[/red]")

        await close_db()

    asyncio.run(_resume())


@app.command()
def status(project: int = typer.Option(..., "--project", "-p", help="项目 ID")):
    """查看项目状态"""
    from ..storage.config import load_settings
    settings = load_settings()

    async def _status():
        from ..storage.db import init_db, close_db
        await init_db(settings)
        from ..storage.repositories import get_project, get_shots, get_characters

        proj = await get_project(project)
        if not proj:
            console.print(f"[red]项目不存在: {project}[/red]")
            return

        chars = await get_characters(project)
        shots = await get_shots(project)

        table = Table(title=f"项目状态: {proj['name']}")
        table.add_column("指标", style="cyan")
        table.add_column("值", style="white")

        table.add_row("状态", proj.get("status", "-"))
        table.add_row("角色数", str(len(chars)))
        table.add_row("分镜总数", str(len(shots)))
        completed = sum(1 for s in shots if s.get("status") == "success")
        failed = sum(1 for s in shots if s.get("status") == "failed")
        table.add_row("已完成分镜", f"{completed}/{len(shots)} (失败: {failed})")
        console.print(table)

        await close_db()

    asyncio.run(_status())


@app.command()
def list():
    """列出所有项目"""
    from ..storage.config import load_settings
    settings = load_settings()

    async def _list():
        from ..storage.db import init_db, close_db, get_cursor
        await init_db(settings)

        async with get_cursor() as cur:
            await cur.execute("SELECT id, name, status, created_at FROM projects ORDER BY id DESC")
            rows = await cur.fetchall()

        if not rows:
            console.print("[yellow]尚无项目[/yellow]")
        else:
            table = Table(title="项目列表")
            table.add_column("ID", style="dim")
            table.add_column("名称", style="white")
            table.add_column("状态", style="cyan")
            table.add_column("创建时间", style="dim")

            for r in rows:
                status_display = {
                    "draft": "[dim]草稿[/dim]",
                    "rendering": "[yellow]渲染中[/yellow]",
                    "done": "[green]已完成[/green]",
                    "failed": "[red]失败[/red]",
                }.get(r.get("status", ""), r.get("status", "-"))
                created = str(r.get("created_at", "-"))[:19]
                table.add_row(str(r["id"]), r["name"], status_display, created)

            console.print(table)

        await close_db()

    asyncio.run(_list())


@app.command()
def web(port: int = typer.Option(8080, "--port", "-p", help="Web 服务端口")):
    """启动 Web 管理台"""
    import uvicorn
    console.print(f"[green]Web 管理台已启动: http://localhost:{port}[/green]")
    uvicorn.run("src.web.server:app", host="0.0.0.0", port=port)


if __name__ == "__main__":
    app()
