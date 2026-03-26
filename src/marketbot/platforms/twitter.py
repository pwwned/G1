from __future__ import annotations

import hashlib
import hmac
import time
import base64
import secrets
import urllib.parse
from pathlib import Path

import httpx

from marketbot.config import Settings
from marketbot.models import PlatformType, PostMetrics, PostResult
from .base import Platform


class TwitterAuth(httpx.Auth):
    """OAuth 1.0a authentication for Twitter API."""

    def __init__(self, api_key: str, api_secret: str, access_token: str, access_secret: str):
        self.api_key = api_key
        self.api_secret = api_secret
        self.access_token = access_token
        self.access_secret = access_secret

    def auth_flow(self, request: httpx.Request):
        oauth_params = {
            "oauth_consumer_key": self.api_key,
            "oauth_nonce": secrets.token_hex(16),
            "oauth_signature_method": "HMAC-SHA1",
            "oauth_timestamp": str(int(time.time())),
            "oauth_token": self.access_token,
            "oauth_version": "1.0",
        }

        # Build signature base string
        method = request.method.upper()
        base_url = str(request.url).split("?")[0]

        all_params = dict(oauth_params)
        if request.url.params:
            all_params.update(dict(request.url.params))

        param_string = "&".join(
            f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
            for k, v in sorted(all_params.items())
        )

        base_string = f"{method}&{urllib.parse.quote(base_url, safe='')}&{urllib.parse.quote(param_string, safe='')}"

        signing_key = f"{urllib.parse.quote(self.api_secret, safe='')}&{urllib.parse.quote(self.access_secret, safe='')}"
        signature = base64.b64encode(
            hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha1).digest()
        ).decode()

        oauth_params["oauth_signature"] = signature

        auth_header = "OAuth " + ", ".join(
            f'{urllib.parse.quote(k, safe="")}="{urllib.parse.quote(v, safe="")}"'
            for k, v in sorted(oauth_params.items())
        )

        request.headers["Authorization"] = auth_header
        yield request


class TwitterClient(Platform):
    """Twitter/X API v2 client."""

    BASE_URL = "https://api.x.com/2"
    UPLOAD_URL = "https://upload.twitter.com/1.1/media/upload.json"

    def __init__(self, settings: Settings):
        self.auth = TwitterAuth(
            settings.twitter_api_key,
            settings.twitter_api_secret,
            settings.twitter_access_token,
            settings.twitter_access_secret,
        )
        self.client = httpx.AsyncClient(auth=self.auth, timeout=30)

    async def post_text(self, text: str) -> PostResult:
        resp = await self.client.post(
            f"{self.BASE_URL}/tweets",
            json={"text": text},
        )
        data = resp.json()

        if resp.status_code != 201:
            return PostResult(
                platform=PlatformType.TWITTER,
                post_id="",
                url="",
                success=False,
                error=str(data),
            )

        tweet_id = data["data"]["id"]
        return PostResult(
            platform=PlatformType.TWITTER,
            post_id=tweet_id,
            url=f"https://x.com/i/status/{tweet_id}",
            success=True,
        )

    async def _upload_media(self, file_path: Path) -> str:
        """Upload media via v1.1 endpoint. Returns media_id string."""
        with open(file_path, "rb") as f:
            resp = await self.client.post(
                self.UPLOAD_URL,
                files={"media": f},
            )
        resp.raise_for_status()
        return resp.json()["media_id_string"]

    async def post_image(self, image_url: str, caption: str) -> PostResult:
        # Download image first, then upload to Twitter
        async with httpx.AsyncClient() as dl:
            img_resp = await dl.get(image_url)
            img_resp.raise_for_status()

        resp = await self.client.post(
            self.UPLOAD_URL,
            files={"media": ("image.jpg", img_resp.content, "image/jpeg")},
        )
        resp.raise_for_status()
        media_id = resp.json()["media_id_string"]

        tweet_resp = await self.client.post(
            f"{self.BASE_URL}/tweets",
            json={"text": caption, "media": {"media_ids": [media_id]}},
        )
        data = tweet_resp.json()

        if tweet_resp.status_code != 201:
            return PostResult(
                platform=PlatformType.TWITTER,
                post_id="",
                url="",
                success=False,
                error=str(data),
            )

        tweet_id = data["data"]["id"]
        return PostResult(
            platform=PlatformType.TWITTER,
            post_id=tweet_id,
            url=f"https://x.com/i/status/{tweet_id}",
            success=True,
        )

    async def post_video(self, video_path: Path, caption: str) -> PostResult:
        media_id = await self._upload_media(video_path)
        resp = await self.client.post(
            f"{self.BASE_URL}/tweets",
            json={"text": caption, "media": {"media_ids": [media_id]}},
        )
        data = resp.json()

        if resp.status_code != 201:
            return PostResult(
                platform=PlatformType.TWITTER,
                post_id="",
                url="",
                success=False,
                error=str(data),
            )

        tweet_id = data["data"]["id"]
        return PostResult(
            platform=PlatformType.TWITTER,
            post_id=tweet_id,
            url=f"https://x.com/i/status/{tweet_id}",
            success=True,
        )

    async def get_metrics(self, post_id: str) -> PostMetrics:
        resp = await self.client.get(
            f"{self.BASE_URL}/tweets/{post_id}",
            params={"tweet.fields": "public_metrics"},
        )
        resp.raise_for_status()
        metrics = resp.json()["data"]["public_metrics"]
        return PostMetrics(
            post_id=post_id,
            platform=PlatformType.TWITTER,
            likes=metrics.get("like_count", 0),
            comments=metrics.get("reply_count", 0),
            shares=metrics.get("retweet_count", 0),
            views=metrics.get("impression_count", 0),
        )

    async def close(self) -> None:
        await self.client.aclose()
