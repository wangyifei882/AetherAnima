from pathlib import Path
from datetime import datetime


def ensure_dir(path: str) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def timestamped_filename(prefix: str, ext: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return f"{prefix}_{ts}.{ext}"


def _asset_root(assets_dir: str, project_id: int = 0) -> Path:
    root = Path(assets_dir)
    if project_id:
        root = root / f"project_{project_id}"
    return root


def shot_video_path(assets_dir: str, shot_index: int, project_id: int = 0) -> str:
    d = ensure_dir(str(_asset_root(assets_dir, project_id) / "shots"))
    return str(d / f"shot_{shot_index:04d}.mp4")


def shot_tail_frame_path(assets_dir: str, shot_index: int, project_id: int = 0) -> str:
    d = ensure_dir(str(_asset_root(assets_dir, project_id) / "shots"))
    return str(d / f"shot_{shot_index:04d}_tail.jpg")


def shot_audio_path(assets_dir: str, shot_index: int, project_id: int = 0) -> str:
    d = ensure_dir(str(_asset_root(assets_dir, project_id) / "audio"))
    return str(d / f"shot_{shot_index:04d}_tts.mp3")


def char_card_path(assets_dir: str, character_name: str, project_id: int = 0) -> str:
    d = ensure_dir(str(_asset_root(assets_dir, project_id) / "chars"))
    safe_name = character_name.replace(" ", "_").replace("/", "_")
    return str(d / f"{safe_name}_card.png")


def scene_image_path(assets_dir: str, scene_name: str, project_id: int = 0) -> str:
    d = ensure_dir(str(_asset_root(assets_dir, project_id) / "chars"))
    safe_name = scene_name.replace(" ", "_").replace("/", "_")
    return str(d / f"scene_{safe_name}_card.png")


def output_video_path(assets_dir: str, project_id: int = 0) -> str:
    d = ensure_dir(str(_asset_root(assets_dir, project_id) / "output"))
    return str(d / timestamped_filename("final", "mp4"))
