from click.testing import CliRunner
from marketbot.cli import cli


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "MarketBot" in result.output


def test_template_list():
    runner = CliRunner()
    result = runner.invoke(cli, ["template", "--list"])
    assert result.exit_code == 0
    assert "default" in result.output


def test_template_render():
    runner = CliRunner()
    result = runner.invoke(cli, ["template", "--render", "default", "--var", "headline=Hello!"])
    assert result.exit_code == 0
    assert "Hello!" in result.output


def test_analytics_empty():
    runner = CliRunner()
    result = runner.invoke(cli, ["analytics"])
    assert result.exit_code == 0
    assert "Analytics" in result.output
