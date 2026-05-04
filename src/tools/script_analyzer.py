import time
import logging

from .base_tool import BaseTool, ToolResult
from ..llm.client import chat_completion
from ..llm.parsers import parse_script_analysis
from ..llm.prompts import DIRECTOR_ANALYZER_SYSTEM as SCRIPT_ANALYZER_SYSTEM

logger = logging.getLogger(__name__)


class ScriptAnalyzer(BaseTool):
    name = "script_analyzer"
    description = "分析剧本，提取角色和分镜"

    async def execute(self, script: str, model: str = "deepseek-v4-flash") -> ToolResult:
        start = time.monotonic()
        try:
            raw = await chat_completion(
                system_prompt=SCRIPT_ANALYZER_SYSTEM,
                user_message=script,
                model=model,
                response_json=True,
            )
            result = parse_script_analysis(raw)
            elapsed_ms = int((time.monotonic() - start) * 1000)
            logger.info(f"剧本分析完成: {len(result.characters)} 角色, {len(result.shots)} 分镜, {elapsed_ms}ms")
            return ToolResult(success=True, data=result)
        except Exception as e1:
            # JSON 解析失败 → 让 LLM 修复（不加 response_json 限制，手动提取）
            logger.warning(f"JSON 解析失败 ({e1})，请求 LLM 修复...")
            try:
                fix_prompt = (
                    f"以下 JSON 有语法错误：{str(e1)[:200]}\n"
                    f"请修复并输出完整 JSON。只输出 JSON，不要 markdown 代码块，不要任何解释文字：\n\n{raw[-6000:]}"
                )
                raw2 = await chat_completion(
                    system_prompt="你是 JSON 修复专家。只输出纯 JSON，不要 ``` 包裹，不要解释。",
                    user_message=fix_prompt,
                    model=model,
                    response_json=False,
                    max_tokens=8192,
                )
                result = parse_script_analysis(raw2)
                elapsed_ms = int((time.monotonic() - start) * 1000)
                logger.info(f"JSON 修复成功: {len(result.characters)} 角色, {len(result.shots)} 分镜")
                return ToolResult(success=True, data=result)
            except Exception as e2:
                elapsed_ms = int((time.monotonic() - start) * 1000)
                logger.error(f"剧本分析失败 (修复也失败): {e2}")
                return ToolResult(success=False, error=str(e2))
