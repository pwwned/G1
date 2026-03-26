from __future__ import annotations

import asyncio
import json
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

from marketbot.config import Settings
from marketbot.models import PlatformType, ScheduledPost
from marketbot.platforms import InstagramClient, TwitterClient, TikTokClient
from marketbot.analytics import Analytics


class PostScheduler:
    """Schedule posts to be published at specific times."""

    def __init__(self, settings: Settings):
        self.settings = settings
        jobstores = {
            "default": SQLAlchemyJobStore(url=f"sqlite:///{settings.db_path}")
        }
        self.scheduler = AsyncIOScheduler(jobstores=jobstores)
        self.analytics = Analytics(settings.db_path)

    async def _execute_post(self, platforms_json: str, content: str, media_path: str | None) -> None:
        """Execute a scheduled post across specified platforms."""
        platforms = json.loads(platforms_json)
        settings = self.settings

        for platform_name in platforms:
            platform_type = PlatformType(platform_name)
            client = None

            try:
                if platform_type == PlatformType.TWITTER and settings.twitter_configured():
                    client = TwitterClient(settings)
                    result = await client.post_text(content)
                elif platform_type == PlatformType.INSTAGRAM and settings.instagram_configured():
                    client = InstagramClient(settings)
                    if media_path:
                        result = await client.post_image(media_path, content)
                    else:
                        result = await client.post_text(content)
                elif platform_type == PlatformType.TIKTOK and settings.tiktok_configured():
                    client = TikTokClient(settings)
                    result = await client.post_text(content)
                else:
                    continue

                await self.analytics.record_post(result, content, media_path or "")
            finally:
                if client:
                    await client.close()

    def schedule_post(self, post: ScheduledPost) -> str:
        """Schedule a post. Returns job ID."""
        platforms_json = json.dumps([p.value for p in post.platforms])

        job = self.scheduler.add_job(
            self._execute_post,
            "date",
            run_date=post.scheduled_at,
            args=[platforms_json, post.content, post.media_path],
            id=post.job_id,
        )
        return job.id

    def cancel_post(self, job_id: str) -> bool:
        """Cancel a scheduled post."""
        try:
            self.scheduler.remove_job(job_id)
            return True
        except Exception:
            return False

    def list_pending(self) -> list[dict]:
        """List all pending scheduled jobs."""
        jobs = self.scheduler.get_jobs()
        return [
            {
                "job_id": job.id,
                "next_run": str(job.next_run_time),
                "args": job.args,
            }
            for job in jobs
        ]

    def start(self) -> None:
        """Start the scheduler."""
        self.scheduler.start()

    def stop(self) -> None:
        """Stop the scheduler."""
        self.scheduler.shutdown(wait=False)

    async def run_forever(self) -> None:
        """Start scheduler and run until interrupted."""
        self.start()
        try:
            while True:
                await asyncio.sleep(1)
        except (KeyboardInterrupt, asyncio.CancelledError):
            self.stop()
            await self.analytics.close()
