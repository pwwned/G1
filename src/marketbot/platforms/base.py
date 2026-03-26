from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from marketbot.models import PostMetrics, PostResult


class Platform(ABC):
    """Abstract base class for social media platform clients."""

    @abstractmethod
    async def post_text(self, text: str) -> PostResult:
        """Publish a text-only post."""

    @abstractmethod
    async def post_image(self, image_url: str, caption: str) -> PostResult:
        """Publish an image post with caption."""

    @abstractmethod
    async def post_video(self, video_path: Path, caption: str) -> PostResult:
        """Publish a video post with caption."""

    @abstractmethod
    async def get_metrics(self, post_id: str) -> PostMetrics:
        """Fetch engagement metrics for a post."""

    @abstractmethod
    async def close(self) -> None:
        """Clean up resources."""
