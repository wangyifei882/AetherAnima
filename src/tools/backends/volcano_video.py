"""火山方舟 Doubao-Seedance-1.5-pro 视频生成后端

API: POST /api/v3/contents/generations/tasks (提交任务)
     GET  /api/v3/contents/generations/tasks/{id} (查询任务)
"""

import asyncio
import base64
import logging
import time
from pathlib import Path

import aiohttp

logger = logging.getLogger(__name__)


class VolcanoVideoBackend:
    """火山方舟 Doubao-Seedance 图生视频/文生视频后端"""

    def __init__(self, api_key: str, base_url: str = "https://ark.cn-beijing.volces.com/api/v3", endpoint_id: str = ""):
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._endpoint_id = endpoint_id  # 预留，Seedance 不需要

    async def generate(
        self,
        prompt: str,
        image_refs: list[str] | None = None,
        first_frame: str | None = None,
        duration: float = 5.0,
        resolution: str = "1080p",
    ) -> bytes:
        """生成视频：提交任务（一次性）→ 轮询+下载（可重试）"""
        task_id = await self._submit_task(prompt, image_refs, first_frame, duration, resolution)
        logger.info(f"火山方舟任务已提交: {task_id}")

        # 只对轮询和下载重试，不重复提交任务
        last_error = None
        for attempt in range(3):
            try:
                video_url = await self._poll_task(task_id)
                return await self._download(video_url)
            except Exception as e:
                last_error = e
                if attempt < 2:
                    logger.warning(f"视频生成轮询失败 (attempt {attempt+1}/3): {e}，重试中...")
                    await asyncio.sleep(2)
        raise RuntimeError(f"视频生成失败（task={task_id}）: {last_error}")

    async def _submit_task(
        self, prompt: str, image_refs: list[str] | None,
        first_frame: str | None, duration: float, resolution: str,
    ) -> str:
        """提交视频生成任务到 /contents/generations/tasks"""
        # 组装 prompt 参数
        prompt_with_params = f"{prompt} --duration {int(duration)} --camerafixed false --watermark true"

        content: list[dict] = [
            {"type": "text", "text": prompt_with_params},
        ]

        # 角色参考图：优先用首帧（image-to-video 模式）
        ref_image = first_frame or (image_refs[0] if image_refs else None)
        if ref_image:
            url = _to_image_url(ref_image)
            if url:
                content.append({
                    "type": "image_url",
                    "image_url": {"url": url},
                })

        payload = {
            "model": "doubao-seedance-1-5-pro-251215",
            "content": content,
        }

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._base_url}/contents/generations/tasks"

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url, json=payload, headers=headers,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                data = await resp.json()
                if resp.status != 200:
                    raise RuntimeError(f"火山方舟提交任务失败 [{resp.status}]: {data}")
                task_id = data.get("id")
                if not task_id:
                    raise RuntimeError(f"未获取到 task_id: {data}")
                logger.info(f"火山方舟任务已提交: {task_id}")
                return task_id

    async def _poll_task(self, task_id: str, max_wait: int = 600, interval: int = 5) -> str:
        """轮询 /contents/generations/tasks/{id}，返回视频下载 URL"""
        headers = {"Authorization": f"Bearer {self._api_key}"}
        url = f"{self._base_url}/contents/generations/tasks/{task_id}"
        deadline = time.monotonic() + max_wait

        async with aiohttp.ClientSession() as session:
            while time.monotonic() < deadline:
                async with session.get(
                    url, headers=headers,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    data = await resp.json()
                    status = data.get("status", "")

                    if status in ("succeeded", "completed", "done"):
                        # 多种可能的响应格式
                        video_url = (
                            data.get("video_url")
                            or data.get("output", {}).get("video_url")
                            or data.get("content", {}).get("video_url")
                        )
                        if video_url:
                            return video_url
                        # content 也可能是列表
                        content = data.get("content")
                        if isinstance(content, list):
                            for item in content:
                                if isinstance(item, dict):
                                    if item.get("type") == "video_url":
                                        return item["video_url"]["url"]
                                    if item.get("video_url"):
                                        return item["video_url"]
                        raise RuntimeError(f"任务完成但无视频 URL: {data}")

                    if status in ("failed", "error", "cancelled"):
                        error = data.get("error", data.get("message", "未知错误"))
                        raise RuntimeError(f"视频生成失败 [{task_id}]: {error}")

                    logger.info(f"视频生成中 [{task_id}]: {status}, {interval}s 后重试...")
                    await asyncio.sleep(interval)

        raise TimeoutError(f"视频生成超时 [{task_id}]，超过 {max_wait}s")

    async def _download(self, url: str) -> bytes:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=120)) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"下载视频失败: HTTP {resp.status}")
                return await resp.read()


def _to_image_url(path: str) -> str | None:
    """如果 path 是远程 URL 直接返回，否则编码为 base64 data URI"""
    if path.startswith("http://") or path.startswith("https://"):
        return path
    try:
        p = Path(path)
        if not p.exists():
            return None
        ext = p.suffix.lower().lstrip(".")
        mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp"}.get(ext, "png")
        data = p.read_bytes()
        b64 = base64.b64encode(data).decode()
        return f"data:image/{mime};base64,{b64}"
    except Exception as e:
        logger.warning(f"图片编码失败 [{path}]: {e}")
        return None
