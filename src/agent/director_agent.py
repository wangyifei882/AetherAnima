"""AI 导演 Agent — 编排 DirectorAgent + VideoGenAgent 工作流"""

from __future__ import annotations

import logging
from typing import Optional

from langgraph.checkpoint.memory import MemorySaver

from .state import DirectorAgentState
from .workflow import build_workflow

logger = logging.getLogger(__name__)


def _register_backends(config: dict):
    """根据配置注册可插拔后端"""
    from ..tools.base_tool import ToolBackendRegistry

    api_key = config.get("video_api_key", "") or config.get("image_api_key", "")
    mock_all = config.get("mock_all", False) or config.get("mock_video", False)

    # 图片生成
    if mock_all:
        from ..tools.backends.mock_image import MockImageBackend
        ToolBackendRegistry.register("image_generator", "volcano", lambda: MockImageBackend(config))
        ToolBackendRegistry.register("image_generator", "mock", lambda: MockImageBackend(config))
        logger.info("已注册: image_generator -> mock (FFmpeg 本地)")
    elif api_key:
        from ..tools.backends.volcano_image import VolcanoImageBackend
        ToolBackendRegistry.register(
            "image_generator", "volcano",
            lambda: VolcanoImageBackend(api_key=api_key),
        )
        logger.info("已注册: image_generator -> volcano (Seedream-4.5)")

    # 视频生成
    mock = config.get("mock_video", False)
    if mock:
        from ..tools.backends.mock_video import MockVideoBackend
        ToolBackendRegistry.register("video_generator", "mock", lambda: MockVideoBackend(config))
        ToolBackendRegistry.register("video_generator", "volcano", lambda: MockVideoBackend(config))
        logger.info("已注册: video_generator -> mock (FFmpeg 本地)")
    elif api_key:
        from ..tools.backends.volcano_video import VolcanoVideoBackend
        ToolBackendRegistry.register(
            "video_generator", "volcano",
            lambda: VolcanoVideoBackend(
                api_key=api_key,
                base_url=config.get("video_base_url", "https://ark.cn-beijing.volces.com/api/v3"),
                endpoint_id=config.get("video_endpoint_id", ""),
            ),
        )
        logger.info("已注册: video_generator -> volcano (Seedance-1.5)")


class DirectorAgent:
    """核心编排器"""

    def __init__(self, config: dict):
        self._config = config
        _register_backends(config)
        self._graph = build_workflow().compile(checkpointer=MemorySaver())

    async def run(self, script: str, project_id: int = 0) -> Optional[str]:
        state = DirectorAgentState(
            project_id=project_id,
            raw_script=script,
            tools_config={**self._config, "project_id": project_id},
        )
        config = {"configurable": {"thread_id": str(project_id)}}
        try:
            result = await self._graph.ainvoke(state, config)
            output = result.get("output_video_path", "")
            return output if output else None
        except Exception as e:
            logger.error(f"工作流执行失败: {e}")
            raise

    async def resume(self, project_id: int) -> Optional[str]:
        config = {"configurable": {"thread_id": str(project_id)}}
        try:
            checkpoint = await self._graph.aget_state(config)
            if checkpoint.values:
                result = await self._graph.ainvoke(None, config)
                output = result.get("output_video_path", "")
                return output if output else None
            logger.warning(f"未找到项目 {project_id} 的 checkpoint")
            return None
        except Exception as e:
            logger.error(f"恢复执行失败: {e}")
            raise
