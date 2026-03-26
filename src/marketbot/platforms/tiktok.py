from __future__ import annotations

import asyncio
from pathlib import Path

import httpx

from marketbot.config import Settings
from marketbot.models import PlatformType, PostMetrics, PostResult
from .base import Platform


class TikTokClient(Platform):
    """TikTok Content Posting API client."""

    BASE_URL = "https://open.tiktokapis.com/v2"

    def __init__(self, settings: Settings):
        self.access_token = settings.tiktok_access_token
        self.client = httpx.AsyncClient(timeout=120)

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        }

    async def post_text(self, text: str) -> PostResult:
        """TikTok doesn't support text-only posts."""
        return PostResult(
            platform=PlatformType.TIKTOK,
            post_id="",
            url="",
            success=False,
            error="TikTok requires video content. Text-only posts are not supported.",
        )

    async def post_image(self, image_url: str, caption: str) -> PostResult:
        """Post a photo to TikTok using photo post mode."""
        try:
            # Initialize photo post
            resp = await self.client.post(
                f"{self.BASE_URL}/post/publish/content/init/",
                headers=self._headers(),
                json={
                    "post_info": {
                        "title": caption,
                        "privacy_level": "SELF_ONLY",  # Default to private until app is audited
                    },
                    "source_info": {
                        "source": "PULL_FROM_URL",
                        "photo_images": [image_url],
                    },
                    "post_mode": "DIRECT_POST",
                    "media_type": "PHOTO",
                },
            )
            data = resp.json()

            if resp.status_code != 200 or data.get("error", {}).get("code") != "ok":
                return PostResult(
                    platform=PlatformType.TIKTOK,
                    post_id="",
                    url="",
                    success=False,
                    error=str(data.get("error", data)),
                )

            publish_id = data["data"]["publish_id"]

            # Poll for completion
            post_id = await self._poll_status(publish_id)
            if not post_id:
                return PostResult(
                    platform=PlatformType.TIKTOK,
                    post_id=publish_id,
                    url="",
                    success=False,
                    error="Publishing timed out",
                )

            return PostResult(
                platform=PlatformType.TIKTOK,
                post_id=post_id,
                url=f"https://www.tiktok.com/@me/video/{post_id}",
                success=True,
            )
        except Exception as e:
            return PostResult(
                platform=PlatformType.TIKTOK,
                post_id="",
                url="",
                success=False,
                error=str(e),
            )

    async def post_video(self, video_path: Path, caption: str) -> PostResult:
        """Upload and post a video to TikTok using chunked upload."""
        try:
            file_size = video_path.stat().st_size

            # Initialize upload
            resp = await self.client.post(
                f"{self.BASE_URL}/post/publish/inbox/video/init/",
                headers=self._headers(),
                json={
                    "post_info": {
                        "title": caption,
                        "privacy_level": "SELF_ONLY",
                    },
                    "source_info": {
                        "source": "FILE_UPLOAD",
                        "video_size": file_size,
                        "chunk_size": min(file_size, 10_000_000),  # 10MB chunks
                        "total_chunk_count": max(1, file_size // 10_000_000 + (1 if file_size % 10_000_000 else 0)),
                    },
                },
            )
            data = resp.json()

            if resp.status_code != 200:
                return PostResult(
                    platform=PlatformType.TIKTOK,
                    post_id="",
                    url="",
                    success=False,
                    error=str(data),
                )

            upload_url = data["data"]["upload_url"]
            publish_id = data["data"]["publish_id"]

            # Upload video chunks
            chunk_size = 10_000_000
            with open(video_path, "rb") as f:
                chunk_idx = 0
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    offset = chunk_idx * chunk_size
                    await self.client.put(
                        upload_url,
                        headers={
                            "Content-Range": f"bytes {offset}-{offset + len(chunk) - 1}/{file_size}",
                            "Content-Type": "video/mp4",
                        },
                        content=chunk,
                    )
                    chunk_idx += 1

            # Poll for status
            post_id = await self._poll_status(publish_id)
            if not post_id:
                return PostResult(
                    platform=PlatformType.TIKTOK,
                    post_id=publish_id,
                    url="",
                    success=False,
                    error="Publishing timed out",
                )

            return PostResult(
                platform=PlatformType.TIKTOK,
                post_id=post_id,
                url=f"https://www.tiktok.com/@me/video/{post_id}",
                success=True,
            )
        except Exception as e:
            return PostResult(
                platform=PlatformType.TIKTOK,
                post_id="",
                url="",
                success=False,
                error=str(e),
            )

    async def _poll_status(self, publish_id: str, max_wait: int = 60) -> str | None:
        """Poll publish status. Returns post_id if successful, None on timeout."""
        for _ in range(max_wait // 3):
            resp = await self.client.post(
                f"{self.BASE_URL}/post/publish/status/fetch/",
                headers=self._headers(),
                json={"publish_id": publish_id},
            )
            data = resp.json()
            status = data.get("data", {}).get("status")

            if status == "PUBLISH_COMPLETE":
                return data["data"].get("publicaly_available_post_id", [publish_id])[0]
            if status in ("FAILED", "PUBLISH_FAILED"):
                return None

            await asyncio.sleep(3)
        return None

    async def post_video_url(self, video_url: str, caption: str) -> PostResult:
        """Post a video from a URL (pull from URL method)."""
        try:
            resp = await self.client.post(
                f"{self.BASE_URL}/post/publish/content/init/",
                headers=self._headers(),
                json={
                    "post_info": {
                        "title": caption,
                        "privacy_level": "SELF_ONLY",
                    },
                    "source_info": {
                        "source": "PULL_FROM_URL",
                        "video_url": video_url,
                    },
                    "post_mode": "DIRECT_POST",
                    "media_type": "VIDEO",
                },
            )
            data = resp.json()

            if resp.status_code != 200:
                return PostResult(
                    platform=PlatformType.TIKTOK,
                    post_id="",
                    url="",
                    success=False,
                    error=str(data),
                )

            publish_id = data["data"]["publish_id"]
            post_id = await self._poll_status(publish_id)

            return PostResult(
                platform=PlatformType.TIKTOK,
                post_id=post_id or publish_id,
                url=f"https://www.tiktok.com/@me/video/{post_id}" if post_id else "",
                success=bool(post_id),
                error=None if post_id else "Publishing timed out",
            )
        except Exception as e:
            return PostResult(
                platform=PlatformType.TIKTOK,
                post_id="",
                url="",
                success=False,
                error=str(e),
            )

    async def get_metrics(self, post_id: str) -> PostMetrics:
        resp = await self.client.post(
            f"{self.BASE_URL}/video/query/",
            headers=self._headers(),
            json={
                "filters": {"video_ids": [post_id]},
                "fields": ["like_count", "comment_count", "share_count", "view_count"],
            },
        )
        resp.raise_for_status()
        videos = resp.json().get("data", {}).get("videos", [])
        video = videos[0] if videos else {}

        return PostMetrics(
            post_id=post_id,
            platform=PlatformType.TIKTOK,
            likes=video.get("like_count", 0),
            comments=video.get("comment_count", 0),
            shares=video.get("share_count", 0),
            views=video.get("view_count", 0),
        )

    async def close(self) -> None:
        await self.client.aclose()
