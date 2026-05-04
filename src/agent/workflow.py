"""工作流图 — DirectorAgent → VideoGenAgent"""

from langgraph.graph import StateGraph, END

from .state import DirectorAgentState
from ..models import ReviewStatus
from .nodes import (
    parse_script_node,
    gen_char_cards_node,
    gen_scene_images_node,
    human_review_node,
    video_render_node,
    compose_final_node,
)


def build_workflow() -> StateGraph:
    wf = StateGraph(DirectorAgentState)

    # ── DirectorAgent 节点 ──
    wf.add_node("parse_script", parse_script_node)
    wf.add_node("gen_char_cards", gen_char_cards_node)
    wf.add_node("gen_scene_images", gen_scene_images_node)
    wf.add_node("human_review", human_review_node)

    # ── VideoGenAgent 节点 ──
    wf.add_node("video_render", video_render_node)
    wf.add_node("compose_final", compose_final_node)

    # ── 边 ──
    wf.set_entry_point("parse_script")
    wf.add_edge("parse_script", "gen_char_cards")
    wf.add_edge("gen_char_cards", "gen_scene_images")
    wf.add_edge("gen_scene_images", "human_review")

    # 审核条件边
    wf.add_conditional_edges(
        "human_review",
        _route_after_review,
        {"approved": "video_render", "rejected": "gen_char_cards"},
    )

    # 视频渲染循环
    wf.add_conditional_edges(
        "video_render",
        _route_after_render,
        {"continue": "video_render", "done": "compose_final"},
    )

    wf.add_edge("compose_final", END)
    return wf


def _route_after_review(state: DirectorAgentState) -> str:
    if state.review_status == ReviewStatus.APPROVED.value:
        return "approved"
    return "rejected"


def _route_after_render(state: DirectorAgentState) -> str:
    if state.current_shot_index >= len(state.shots):
        return "done"
    return "continue"
