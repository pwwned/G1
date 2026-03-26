# MarketBot

Marketing bot for **Instagram**, **Twitter/X**, and **TikTok**.

## Features

- Post content to Instagram, Twitter/X, and TikTok from a single CLI
- Schedule posts for future publishing
- Content templates with Jinja2 rendering
- Analytics tracking with SQLite storage
- OAuth 1.0a auth for Twitter, Graph API for Instagram, Content Posting API for TikTok

## Setup

```bash
# Install
pip install -e .

# Configure API keys
cp .env.example .env
# Edit .env with your API credentials
```

### API Credentials

| Platform | Where to get |
|---|---|
| Instagram | [Meta Developer Portal](https://developers.facebook.com/) - Instagram Graph API |
| Twitter/X | [X Developer Portal](https://developer.x.com/) - API v2 with OAuth 1.0a |
| TikTok | [TikTok Developer Portal](https://developers.tiktok.com/) - Content Posting API |

## Usage

### Post to platforms

```bash
# Post text to Twitter
marketbot post -p twitter -t "Hello from MarketBot!"

# Post image to Instagram and Twitter
marketbot post -p instagram -p twitter -t "Check this out!" -m "https://example.com/image.jpg"

# Post using a template
marketbot post -p twitter -t "body text" --template product_launch --var "headline=Big News!"
```

### Schedule posts

```bash
# Schedule a post
marketbot schedule -p twitter -p instagram -t "Scheduled post!" --at "2026-04-01 10:00"

# List pending posts
marketbot schedule --list-pending

# Cancel a scheduled post
marketbot schedule --cancel <job_id>

# Run the scheduler daemon
marketbot run
```

### Templates

```bash
# List available templates
marketbot template --list

# Preview a rendered template
marketbot template --render default --var "headline=Hello!" --var "body=World"
```

### Analytics

```bash
# View last 7 days summary
marketbot analytics

# View last 30 days
marketbot analytics --days 30
```

## Project Structure

```
src/marketbot/
  cli.py              # CLI commands
  config.py           # Settings from .env
  models.py           # Data models
  db.py               # SQLite database
  scheduler.py        # Post scheduling (APScheduler)
  templates.py        # Content template engine
  analytics.py        # Analytics tracking
  platforms/
    base.py           # Abstract platform interface
    instagram.py      # Instagram Graph API
    twitter.py        # Twitter/X API v2
    tiktok.py         # TikTok Content Posting API
```

## Notes

- **Instagram** requires publicly accessible image/video URLs (no local file upload via Graph API)
- **TikTok** posts default to private visibility until your app passes TikTok's audit process
- **Twitter** media uploads use the v1.1 API (v2 doesn't have its own media endpoint)
