from enum import Enum


class ShotStatus(str, Enum):
    PENDING = "pending"
    RENDERING = "rendering"
    SUCCESS = "success"
    FAILED = "failed"


class ProjectStatus(str, Enum):
    DRAFT = "draft"
    PLANNING = "planning"
    ASSETS = "assets"
    RENDERING = "rendering"
    DONE = "done"
    FAILED = "failed"


class RoleType(str, Enum):
    PROTAGONIST = "protagonist"
    SUPPORTING = "supporting"
    MINOR = "minor"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class CameraMovement(str, Enum):
    PUSH = "推"
    PULL = "拉"
    PAN = "摇"
    TILT = "移"
    TRACK = "跟"
    WHIP = "甩"
    FIXED = "固定机位"
