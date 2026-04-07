from typer.testing import CliRunner

from screener_stocks.interfaces.cli import app


runner = CliRunner()


def test_profiles_list_command():
    result = runner.invoke(app, ["profiles", "list"])
    assert result.exit_code == 0
    assert "quality_momentum" in result.stdout
