from __future__ import annotations

import json
import logging
from typing import Optional

from openai import AsyncOpenAI

from ..storage.config import Settings
from ..utils.retry import retry

logger = logging.getLogger(__name__)

_llm_client: Optional[AsyncOpenAI] = None
_system_prompts: dict[str, str] = {}


def init_llm(settings: Settings, prompts: dict[str, str] | None = None):
    global _llm_client, _system_prompts
    _llm_client = AsyncOpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
    )
    if prompts:
        _system_prompts.update(prompts)
    logger.info(f"LLM 客户端已初始化: {settings.llm_base_url} model={settings.llm_model}")


def get_llm_client() -> AsyncOpenAI:
    if _llm_client is None:
        raise RuntimeError("LLM 客户端未初始化，请先调用 init_llm()")
    return _llm_client


@retry(max_attempts=3, base_delay=1.0)
async def chat_completion(
    system_prompt: str,
    user_message: str,
    model: str = "deepseek-chat",
    temperature: float = 0.7,
    max_tokens: int = 4096,
    response_json: bool = False,
) -> str:
    client = get_llm_client()
    kwargs = dict(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    if response_json:
        kwargs["response_format"] = {"type": "json_object"}

    response = await client.chat.completions.create(**kwargs)
    msg = response.choices[0].message
    # DeepSeek v4-pro: reasoning_content 有内容但 content 可能为空
    content = msg.content or ""
    if not content.strip() and hasattr(msg, "reasoning_content") and msg.reasoning_content:
        content = msg.reasoning_content
    return content
