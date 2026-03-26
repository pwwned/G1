from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class PlatformType(str, Enum):
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    TIKTOK = "tiktok"


@dataclass
class PostResult:
    platform: PlatformType
    post_id: str
    url: str
    success: bool
    created_at: datetime = field(default_factory=datetime.utcnow)
    error: str | None = None


@dataclass
class ScheduledPost:
    platforms: list[PlatformType]
    content: str
    scheduled_at: datetime
    media_path: str | None = None
    template_name: str | None = None
    job_id: str | None = None
    status: str = "pending"


@dataclass
class PostMetrics:
    post_id: str
    platform: PlatformType
    likes: int = 0
    comments: int = 0
    shares: int = 0
    views: int = 0
    fetched_at: datetime = field(default_factory=datetime.utcnow)
