from __future__ import annotations

from datetime import datetime, timedelta

import aiosqlite

from marketbot.db import get_db
from marketbot.models import PlatformType, PostMetrics, PostResult
from marketbot.platforms.base import Platform


class Analytics:
    """Track and query post analytics."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._db: aiosqlite.Connection | None = None

    async def _get_db(self) -> aiosqlite.Connection:
        if self._db is None:
            self._db = await get_db(self.db_path)
        return self._db

    async def record_post(self, result: PostResult, content: str = "", media_path: str = "") -> None:
        db = await self._get_db()
        await db.execute(
            "INSERT INTO posts (platform, post_id, content, media_path, status, error) VALUES (?, ?, ?, ?, ?, ?)",
            (
                result.platform.value,
                result.post_id,
                content,
                media_path,
                "success" if result.success else "failed",
                result.error,
            ),
        )
        await db.commit()

    async def fetch_and_store_metrics(self, platform: Platform, post_id: str, platform_type: PlatformType) -> PostMetrics:
        metrics = await platform.get_metrics(post_id)
        db = await self._get_db()
        await db.execute(
            "INSERT INTO metrics (post_id, platform, likes, comments, shares, views) VALUES (?, ?, ?, ?, ?, ?)",
            (post_id, platform_type.value, metrics.likes, metrics.comments, metrics.shares, metrics.views),
        )
        await db.commit()
        return metrics

    async def summary(self, days: int = 7) -> dict:
        db = await self._get_db()
        since = (datetime.utcnow() - timedelta(days=days)).isoformat()

        # Post counts by platform and status
        cursor = await db.execute(
            "SELECT platform, status, COUNT(*) as cnt FROM posts WHERE created_at >= ? GROUP BY platform, status",
            (since,),
        )
        rows = await cursor.fetchall()

        posts_summary = {}
        for row in rows:
            platform = row[0]
            if platform not in posts_summary:
                posts_summary[platform] = {"success": 0, "failed": 0}
            posts_summary[platform][row[1]] = row[2]

        # Latest metrics per platform
        cursor = await db.execute(
            """SELECT platform, SUM(likes), SUM(comments), SUM(shares), SUM(views)
               FROM metrics WHERE fetched_at >= ? GROUP BY platform""",
            (since,),
        )
        metrics_rows = await cursor.fetchall()

        metrics_summary = {}
        for row in metrics_rows:
            metrics_summary[row[0]] = {
                "likes": row[1] or 0,
                "comments": row[2] or 0,
                "shares": row[3] or 0,
                "views": row[4] or 0,
            }

        return {"posts": posts_summary, "metrics": metrics_summary, "period_days": days}

    async def close(self) -> None:
        if self._db:
            await self._db.close()
            self._db = None
