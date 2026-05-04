import logging
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """从 YAML + 环境变量加载配置"""

    llm_provider: str = "deepseek"
    llm_model: str = "deepseek-v4-flash"
    llm_api_key: str = Field(default="", validation_alias="DEEPSEEK_API_KEY")
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 8192

    image_provider: str = "volcano"
    image_api_key: str = Field(default="", validation_alias="VOLCANO_ARK_API_KEY")
    image_style_preset: str = "anime_character_sheet"
    image_resolution: str = "1920x1920"

    video_provider: str = "volcano"
    video_api_key: str = Field(default="", validation_alias="VOLCANO_ARK_API_KEY")
    video_endpoint_id: str = Field(default="", validation_alias="VOLCANO_ENDPOINT_ID")
    video_base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    video_resolution: str = "1080p"
    video_default_duration: float = 5.0
    mock_video: bool = False      # true → 用 Mock 后端，不消耗 API Token

    tts_provider: str = "alibaba"
    tts_api_key: str = Field(default="", validation_alias="ALIBABA_TTS_API_KEY")
    tts_model: str = "cosyvoice-v3-flash"
    tts_voice: str = "longanyang"
    tts_default_speed: float = 1.0

    ffmpeg_bin: str = "D:/offer/moneyprinterTurbo/ffmpeg-8.1-essentials_build/bin"
    sfx_local_library_path: str = "./assets/audio/sfx_library"

    assets_dir: str = "./assets"
    chars_dir: str = "./assets/chars"
    shots_dir: str = "./assets/shots"
    audio_dir: str = "./assets/audio"
    output_dir: str = "./assets/output"

    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "aidongman"

    default_subtitle_font: str = "NotoSansSC-Regular"
    default_subtitle_size: int = 48
    default_subtitle_position: str = "bottom_center"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


def load_settings(config_path: str = "config/settings.yaml") -> Settings:
    """加载 YAML 配置后，再用 .env 环境变量覆盖"""
    settings = Settings()

    yaml_path = Path(config_path)
    if yaml_path.exists():
        with open(yaml_path, "r", encoding="utf-8") as f:
            yaml_data = yaml.safe_load(f)
        if yaml_data:
            _apply_yaml(settings, yaml_data)

    return settings


def _apply_yaml(settings: Settings, data: dict):
    """将 YAML 数据映射到 Settings 字段"""
    mapping = {
        ("llm", "provider"): "llm_provider",
        ("llm", "model"): "llm_model",
        ("llm", "api_key"): "llm_api_key",
        ("llm", "base_url"): "llm_base_url",
        ("llm", "temperature"): "llm_temperature",
        ("llm", "max_tokens"): "llm_max_tokens",
        ("image_generator", "provider"): "image_provider",
        ("image_generator", "api_key"): "image_api_key",
        ("image_generator", "style_preset"): "image_style_preset",
        ("image_generator", "resolution"): "image_resolution",
        ("video_generator", "provider"): "video_provider",
        ("video_generator", "api_key"): "video_api_key",
        ("video_generator", "resolution"): "video_resolution",
        ("video_generator", "default_duration"): "video_default_duration",
        ("video_generator", "mock"): "mock_video",
        ("tts", "provider"): "tts_provider",
        ("tts", "api_key"): "tts_api_key",
        ("tts", "voice_clone_model"): "tts_voice_clone_model",
        ("tts", "default_speed"): "tts_default_speed",
        ("sound_effect", "local_library_path"): "sfx_local_library_path",
        ("paths", "assets_dir"): "assets_dir",
        ("paths", "chars_dir"): "chars_dir",
        ("paths", "shots_dir"): "shots_dir",
        ("paths", "audio_dir"): "audio_dir",
        ("paths", "output_dir"): "output_dir",
        ("mysql", "host"): "mysql_host",
        ("mysql", "port"): "mysql_port",
        ("mysql", "user"): "mysql_user",
        ("mysql", "password"): "mysql_password",
        ("mysql", "database"): "mysql_database",
        ("project", "default_subtitle_font"): "default_subtitle_font",
        ("project", "default_subtitle_size"): "default_subtitle_size",
        ("project", "default_subtitle_position"): "default_subtitle_position",
    }

    for (section, key), attr in mapping.items():
        if section in data and key in data[section]:
            raw = data[section][key]
            if isinstance(raw, str) and raw.startswith("${") and raw.endswith("}"):
                continue  # 保留给环境变量，不覆盖
            setattr(settings, attr, raw)
