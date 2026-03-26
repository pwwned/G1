from __future__ import annotations

import asyncio
from pathlib import Path

import httpx

from marketbot.config import Settings
from marketbot.models import PlatformType, PostMetrics, PostResult
from .base import Platform


class InstagramClient(Platform):
    """Instagram Graph API client."""

    BASE_URL = "https://graph.facebook.com/v19.0"

    def __init__(self, settings: Settings):
        self.access_token = settings.ig_access_token
        self.user_id = settings.ig_user_id
        self.client = httpx.AsyncClient(timeout=60)

    def _params(self, **extra) -> dict:
        return {"access_token": self.access_token, **extra}

    async def post_text(self, text: str) -> PostResult:
        """Instagram doesn't support text-only posts. Creates a text image placeholder."""
        return PostResult(
            platform=PlatformType.INSTAGRAM,
            post_id="",
            url="",
            success=False,
            error="Instagram does not support text-only posts. Use post_image or post_video.",
        )

    async def _create_container(self, **params) -> str:
        """Create a media container and return its ID."""
        resp = await self.client.post(
            f"{self.BASE_URL}/{self.user_id}/media",
            params=self._params(**params),
        )
        resp.raise_for_status()
        return resp.json()["id"]

    async def _wait_for_container(self, container_id: str, max_wait: int = 60) -> bool:
        """Poll container status until FINISHED or timeout."""
        for _ in range(max_wait // 2):
            resp = await self.client.get(
                f"{self.BASE_URL}/{container_id}",
                params=self._params(fields="status_code"),
            )
            status = resp.json().get("status_code")
            if status == "FINISHED":
                return True
            if status == "ERROR":
                return False
            await asyncio.sleep(2)
        return False

    async def _publish_container(self, container_id: str) -> dict:
        """Publish a media container."""
        resp = await self.client.post(
            f"{self.BASE_URL}/{self.user_id}/media_publish",
            params=self._params(creation_id=container_id),
        )
        resp.raise_for_status()
        return resp.json()

    async def post_image(self, image_url: str, caption: str) -> PostResult:
        try:
            container_id = await self._create_container(
                image_url=image_url,
                caption=caption,
            )

            if not await self._wait_for_container(container_id):
                return PostResult(
                    platform=PlatformType.INSTAGRAM,
                    post_id="",
                    url="",
                    success=False,
                    error="Container processing failed or timed out",
                )

            result = await self._publish_container(container_id)
            post_id = result["id"]

            return PostResult(
                platform=PlatformType.INSTAGRAM,
                post_id=post_id,
                url=f"https://www.instagram.com/p/{post_id}/",
                success=True,
            )
        except Exception as e:
            return PostResult(
                platform=PlatformType.INSTAGRAM,
                post_id="",
                url="",
                success=False,
                error=str(e),
            )

    async def post_video(self, video_path: Path, caption: str) -> PostResult:
        """Post a video/Reel. Requires the video to be accessible via URL."""
        return PostResult(
            platform=PlatformType.INSTAGRAM,
            post_id="",
            url="",
            success=False,
            error="Video posting requires a publicly accessible URL. Use post_image with video_url parameter.",
        )

    async def post_reel(self, video_url: str, caption: str) -> PostResult:
        """Post a Reel using a publicly accessible video URL."""
        try:
            container_id = await self._create_container(
                video_url=video_url,
                caption=caption,
                media_type="REELS",
            )

            if not await self._wait_for_container(container_id, max_wait=120):
                return PostResult(
                    platform=PlatformType.INSTAGRAM,
                    post_id="",
                    url="",
                    success=False,
                    error="Reel processing failed or timed out",
                )

            result = await self._publish_container(container_id)
            post_id = result["id"]

            return PostResult(
                platform=PlatformType.INSTAGRAM,
                post_id=post_id,
                url=f"https://www.instagram.com/reel/{post_id}/",
                success=True,
            )
        except Exception as e:
            return PostResult(
                platform=PlatformType.INSTAGRAM,
                post_id="",
                url="",
                success=False,
                error=str(e),
            )

    async def get_metrics(self, post_id: str) -> PostMetrics:
        resp = await self.client.get(
            f"{self.BASE_URL}/{post_id}/insights",
            params=self._params(metric="impressions,reach,likes,comments,shares"),
        )
        resp.raise_for_status()

        metrics_data = {m["name"]: m["values"][0]["value"] for m in resp.json()["data"]}

        return PostMetrics(
            post_id=post_id,
            platform=PlatformType.INSTAGRAM,
            likes=metrics_data.get("likes", 0),
            comments=metrics_data.get("comments", 0),
            shares=metrics_data.get("shares", 0),
            views=metrics_data.get("impressions", 0),
        )

    async def close(self) -> None:
        await self.client.aclose()
