import pytest
from marketbot.config import Settings


@pytest.fixture
def settings():
    return Settings(
        ig_access_token="test_ig_token",
        ig_user_id="test_ig_user",
        twitter_api_key="test_key",
        twitter_api_secret="test_secret",
        twitter_access_token="test_token",
        twitter_access_secret="test_token_secret",
        tiktok_client_key="test_tiktok_key",
        tiktok_client_secret="test_tiktok_secret",
        tiktok_access_token="test_tiktok_token",
        db_path=":memory:",
        templates_dir="templates",
    )
