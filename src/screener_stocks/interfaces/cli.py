from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.prompt import Prompt

from screener_stocks.application.engine import ScreeningService
from screener_stocks.domain.models import ScreenRequest
from screener_stocks.interfaces.rendering import export_result, render_result

app = typer.Typer(help="Config-driven cross-market stock screener.")
profiles_app = typer.Typer(help="Profile discovery commands.")
app.add_typer(profiles_app, name="profiles")
console = Console()
service = ScreeningService()


def _resolve_profile(profile: str | None, config_paths: list[Path]) -> str:
    summaries = service.list_profiles(config_paths)
    if not summaries:
        raise typer.BadParameter("No profiles were found.")
    if profile:
        return profile
    for idx, item in enumerate(summaries, start=1):
        console.print(f"{idx}. {item.id} [{', '.join(item.markets)}] - {item.name}")
    choice = Prompt.ask("Select profile number", choices=[str(idx) for idx in range(1, len(summaries) + 1)])
    return summaries[int(choice) - 1].id


@profiles_app.command("list")
def list_profiles(
    config: Annotated[list[Path] | None, typer.Option("--config", help="Extra profile file or directory")] = None,
) -> None:
    for item in service.list_profiles(config or []):
        console.print(f"{item.id}: {item.name} [{', '.join(item.markets)}]")
        if item.description:
            console.print(f"  {item.description}")
        if item.source_path:
            console.print(f"  {item.source_path}")


@app.command("run")
def run_screen(
    profile: Annotated[str | None, typer.Option("--profile", help="Profile id to run")] = None,
    market: Annotated[list[str] | None, typer.Option("--market", help="Market override")] = None,
    config: Annotated[list[Path] | None, typer.Option("--config", help="Extra profile file or directory")] = None,
    top: Annotated[int | None, typer.Option("--top", help="Override result limit")] = None,
    format_name: Annotated[str, typer.Option("--format", help="Export format: csv, json, both")] = "both",
    out: Annotated[Path, typer.Option("--out", help="Export directory")] = Path("outputs"),
) -> None:
    chosen_profile = _resolve_profile(profile, config or [])
    request = ScreenRequest(
        profile_id=chosen_profile,
        markets=market,
        top_n=top,
        config_paths=config or [],
    )
    result = service.run_screen(request)
    render_result(console, result)
    exported = export_result(result, out, format_name)
    if exported:
        console.print("Exported:")
        for path in exported:
            console.print(f"  {path}")


def main() -> None:
    app()
