from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Instagram Graph API
    ig_access_token: str = ""
    ig_user_id: str = ""

    # Twitter/X API v2 (OAuth 1.0a)
    twitter_api_key: str = ""
    twitter_api_secret: str = ""
    twitter_access_token: str = ""
    twitter_access_secret: str = ""

    # TikTok Content Posting API
    tiktok_client_key: str = ""
    tiktok_client_secret: str = ""
    tiktok_access_token: str = ""

    # General
    db_path: str = "data/marketbot.db"
    templates_dir: str = "templates"

    def instagram_configured(self) -> bool:
        return bool(self.ig_access_token and self.ig_user_id)

    def twitter_configured(self) -> bool:
        return bool(
            self.twitter_api_key
            and self.twitter_api_secret
            and self.twitter_access_token
            and self.twitter_access_secret
        )

    def tiktok_configured(self) -> bool:
        return bool(self.tiktok_access_token and self.tiktok_client_key)
