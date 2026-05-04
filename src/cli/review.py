"""人工审核交互界面"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt

from ..models import Character, Shot, ReviewStatus

console = Console()


def review_characters(characters: list[Character]) -> list[str]:
    """审核角色卡，返回需要重新生成的角色名列表"""
    console.print(Panel("角色卡审核", style="bold cyan"))

    table = Table()
    table.add_column("#", style="dim")
    table.add_column("角色名", style="white")
    table.add_column("描述", style="white")
    table.add_column("状态", style="yellow")

    for i, char in enumerate(characters, 1):
        card_status = "✅ 已有卡片" if char.has_card() else "⏳ 待生成"
        table.add_row(str(i), char.name, char.description[:40], card_status)

    console.print(table)

    rerun_names: list[str] = []
    for char in characters:
        choice = Prompt.ask(
            f"角色 [{char.name}] — 通过审核？",
            choices=["y", "n", "q"],
            default="y",
        )
        if choice == "q":
            break
        if choice == "n":
            rerun_names.append(char.name)

    return rerun_names


def review_shots(shots: list[Shot]) -> tuple[bool, list[int]]:
    """审核分镜表，返回 (全部通过, 需要修改的分镜索引列表)"""
    console.print(Panel(f"分镜表审核 — 共 {len(shots)} 个分镜", style="bold cyan"))

    table = Table()
    table.add_column("#", style="dim")
    table.add_column("场景", style="white")
    table.add_column("出场角色", style="cyan")
    table.add_column("台词", style="yellow")

    for shot in shots:
        chars = "、".join(shot.characters_in_shot)
        dialogue = shot.prompt.dialogue[:30] if shot.prompt.dialogue else "—"
        table.add_row(str(shot.index), shot.scene_description[:40], chars, dialogue)

    console.print(table)

    choice = Prompt.ask(
        "全部通过？",
        choices=["a", "r", "q"],
        default="a",
    )

    if choice == "q":
        return False, []
    if choice == "a":
        return True, []

    # 选择需要修改的分镜
    modify_indices = Prompt.ask("输入需要修改的分镜编号（逗号分隔）", default="")
    try:
        indices = [int(x.strip()) for x in modify_indices.split(",") if x.strip()]
        return False, indices
    except ValueError:
        return True, []
