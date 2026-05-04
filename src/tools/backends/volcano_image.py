"""火山方舟 Doubao-Seedream-4.5 图片生成后端

API: POST /api/v3/images/generations (OpenAI 兼容格式)
"""

import logging
from pathlib import Path

import aiohttp

logger = logging.getLogger(__name__)


class VolcanoImageBackend:
    """火山方舟 Doubao-Seedream 文生图后端"""

    def __init__(self, api_key: str, base_url: str = "https://ark.cn-beijing.volces.com/api/v3"):
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    async def generate(self, prompt: str, style: str = "anime_character_sheet") -> bytes:
        """生成图片，返回图片字节流"""
        full_prompt = prompt
        if style == "anime_character_sheet":
            full_prompt = f"{prompt}，动漫风格，角色三视图（正面、侧面、背面），白色背景，Q版"

        payload = {
            "model": "doubao-seedream-4-5-251128",
            "prompt": full_prompt,
            "n": 1,
            "size": "1920x1920",
        }

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self._base_url}/images/generations",
                json=payload, headers=headers,
                timeout=aiohttp.ClientTimeout(total=120),
            ) as resp:
                data = await resp.json()
                if resp.status != 200:
                    raise RuntimeError(f"Seedream 生图失败 [{resp.status}]: {data}")

                image_url = data.get("data", [{}])[0].get("url")
                if not image_url:
                    raise RuntimeError(f"未获取到图片 URL: {data}")

            async with session.get(image_url, timeout=aiohttp.ClientTimeout(total=60)) as dl:
                logger.info(f"Seedream 生图完成: size={data.get('data', [{}])[0].get('size', '?')}")
                return await dl.read()
