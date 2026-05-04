from pydantic import BaseModel, Field

from .character import Character
from .shot import Shot
from .scene import Scene


class ScriptAnalysisResult(BaseModel):
    characters: list[Character] = Field(default_factory=list)
    scenes: list[Scene] = Field(default_factory=list)
    shots: list[Shot] = Field(default_factory=list)
