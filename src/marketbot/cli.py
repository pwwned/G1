from __future__ import annotations

import asyncio
import json
from datetime import datetime

import click

from marketbot.config import Settings
from marketbot.models import PlatformType, ScheduledPost


def run_async(coro):
    """Run an async function from sync context."""
    return asyncio.run(coro)


@click.group()
@click.pass_context
def cli(ctx):
    """MarketBot - Marketing bot for Instagram, Twitter/X, and TikTok."""
    ctx.ensure_object(dict)
    ctx.obj["settings"] = Settings()


@cli.command()
@click.option("--platform", "-p", multiple=True, required=True, type=click.Choice(["instagram", "twitter", "tiktok"]))
@click.option("--text", "-t", required=True, help="Post content text")
@click.option("--media", "-m", default=None, help="Media URL or path")
@click.option("--template", default=None, help="Template name to use")
@click.option("--var", multiple=True, help="Template variables as key=value")
@click.pass_context
def post(ctx, platform, text, media, template, var):
    """Post content to one or more platforms."""
    settings = ctx.obj["settings"]

    # Render template if specified
    if template:
        from marketbot.templates import TemplateEngine
        engine = TemplateEngine(settings.templates_dir)
        variables = dict(v.split("=", 1) for v in var)
        variables.setdefault("body", text)
        text = engine.render(template, **variables)

    async def _post():
        from marketbot.platforms import InstagramClient, TwitterClient, TikTokClient
        from marketbot.analytics import Analytics

        analytics = Analytics(settings.db_path)
        results = []

        for p in platform:
            pt = PlatformType(p)
            client = None

            try:
                if pt == PlatformType.TWITTER:
                    if not settings.twitter_configured():
                        click.echo("Twitter not configured. Set API keys in .env")
                        continue
                    client = TwitterClient(settings)
                    if media:
                        result = await client.post_image(media, text)
                    else:
                        result = await client.post_text(text)

                elif pt == PlatformType.INSTAGRAM:
                    if not settings.instagram_configured():
                        click.echo("Instagram not configured. Set API keys in .env")
                        continue
                    client = InstagramClient(settings)
                    if media:
                        result = await client.post_image(media, text)
                    else:
                        result = await client.post_text(text)

                elif pt == PlatformType.TIKTOK:
                    if not settings.tiktok_configured():
                        click.echo("TikTok not configured. Set API keys in .env")
                        continue
                    client = TikTokClient(settings)
                    result = await client.post_text(text)

                results.append(result)
                await analytics.record_post(result, text, media or "")

                if result.success:
                    click.echo(f"[{pt.value}] Posted successfully: {result.url}")
                else:
                    click.echo(f"[{pt.value}] Failed: {result.error}")
            finally:
                if client:
                    await client.close()

        await analytics.close()
        return results

    run_async(_post())


@cli.command()
@click.option("--platform", "-p", multiple=True, required=True, type=click.Choice(["instagram", "twitter", "tiktok"]))
@click.option("--text", "-t", required=True, help="Post content text")
@click.option("--at", "schedule_at", required=True, help="Schedule time (YYYY-MM-DD HH:MM)")
@click.option("--media", "-m", default=None, help="Media URL or path")
@click.option("--list-pending", "list_pending", is_flag=True, help="List pending scheduled posts")
@click.option("--cancel", default=None, help="Cancel a scheduled post by job ID")
@click.pass_context
def schedule(ctx, platform, text, schedule_at, media, list_pending, cancel):
    """Schedule posts for future publishing."""
    settings = ctx.obj["settings"]

    from marketbot.scheduler import PostScheduler
    scheduler = PostScheduler(settings)

    if list_pending:
        scheduler.start()
        jobs = scheduler.list_pending()
        if not jobs:
            click.echo("No pending scheduled posts.")
        for job in jobs:
            click.echo(f"  [{job['job_id']}] Next run: {job['next_run']}")
        scheduler.stop()
        return

    if cancel:
        scheduler.start()
        if scheduler.cancel_post(cancel):
            click.echo(f"Cancelled job: {cancel}")
        else:
            click.echo(f"Job not found: {cancel}")
        scheduler.stop()
        return

    scheduled_time = datetime.strptime(schedule_at, "%Y-%m-%d %H:%M")
    platforms = [PlatformType(p) for p in platform]

    scheduled_post = ScheduledPost(
        platforms=platforms,
        content=text,
        scheduled_at=scheduled_time,
        media_path=media,
    )

    scheduler.start()
    job_id = scheduler.schedule_post(scheduled_post)
    click.echo(f"Scheduled post for {schedule_at} (job: {job_id})")
    scheduler.stop()


@cli.command()
@click.option("--list", "list_templates", is_flag=True, help="List available templates")
@click.option("--render", "render_name", default=None, help="Render a template by name")
@click.option("--var", multiple=True, help="Template variables as key=value")
@click.pass_context
def template(ctx, list_templates, render_name, var):
    """Manage content templates."""
    settings = ctx.obj["settings"]
    from marketbot.templates import TemplateEngine
    engine = TemplateEngine(settings.templates_dir)

    if list_templates:
        templates = engine.list_templates()
        if not templates:
            click.echo("No templates found.")
        else:
            click.echo("Available templates:")
            for name in templates:
                click.echo(f"  - {name}")
        return

    if render_name:
        variables = dict(v.split("=", 1) for v in var)
        rendered = engine.render(render_name, **variables)
        click.echo(rendered)
        return

    click.echo("Use --list or --render <name>")


@cli.command()
@click.option("--days", default=7, help="Number of days to include (default: 7)")
@click.pass_context
def analytics(ctx, days):
    """View posting analytics and metrics."""
    settings = ctx.obj["settings"]

    async def _analytics():
        from marketbot.analytics import Analytics
        a = Analytics(settings.db_path)
        summary = await a.summary(days)
        await a.close()
        return summary

    summary = run_async(_analytics())

    click.echo(f"\n=== Analytics (last {summary['period_days']} days) ===\n")

    posts = summary["posts"]
    if not posts:
        click.echo("No posts recorded yet.")
    else:
        click.echo("Posts:")
        for platform, counts in posts.items():
            click.echo(f"  {platform}: {counts['success']} successful, {counts['failed']} failed")

    metrics = summary["metrics"]
    if metrics:
        click.echo("\nEngagement:")
        for platform, m in metrics.items():
            click.echo(f"  {platform}: {m['likes']} likes, {m['comments']} comments, {m['shares']} shares, {m['views']} views")

    click.echo()


@cli.command()
@click.pass_context
def run(ctx):
    """Start the scheduler daemon to process scheduled posts."""
    settings = ctx.obj["settings"]

    from marketbot.scheduler import PostScheduler
    scheduler = PostScheduler(settings)

    click.echo("Starting MarketBot scheduler... Press Ctrl+C to stop.")
    run_async(scheduler.run_forever())


if __name__ == "__main__":
    cli()
