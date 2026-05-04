"""阿里云百炼 CosyVoice TTS 后端（基于 DashScope WebSocket SDK）"""

import logging
import os

logger = logging.getLogger(__name__)


class AlibabaTTSBackend:
    """阿里云百炼 CosyVoice TTS

    使用 DashScope WebSocket API (api-ws/v1/inference)
    模型: cosyvoice-v3-flash / cosyvoice-v3-plus / cosyvoice-v2
    """

    def __init__(self, api_key: str, model: str = "cosyvoice-v3-flash", voice: str = "longanyang"):
        self._api_key = api_key
        self._model = model
        self._voice = voice

    async def synthesize(self, text: str, voice_id: str = "", speed: float = 1.0) -> bytes:
        """TTS 合成，返回 MP3 音频字节"""
        import dashscope
        from dashscope.audio.tts_v2 import SpeechSynthesizer

        # dashscope SDK 通过环境变量读取 key，这里直接设置
        dashscope.api_key = self._api_key

        voice = voice_id or self._voice
        synthesizer = SpeechSynthesizer(model=self._model, voice=voice)

        # call() 会建立 WebSocket 连接，首次调用有连接建立延迟
        audio: bytes = synthesizer.call(text)

        rid = synthesizer.get_last_request_id()
        delay = synthesizer.get_first_package_delay()
        logger.info(f"TTS 合成完成: request_id={rid}, 首包延迟={delay}ms")

        return audio


class AlibabaVoiceCloneBackend:
    """阿里云百炼 音色克隆后端（占位，待接入 CosyVoice 克隆 API）"""

    def __init__(self, api_key: str):
        self._api_key = api_key

    async def clone_voice(self, name: str, audio_file_path: str) -> str:
        """克隆音色，返回 voice_id"""
        raise NotImplementedError("音色克隆 API 待接入")
