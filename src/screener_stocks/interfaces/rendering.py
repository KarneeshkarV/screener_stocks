from __future__ import annotations

from pathlib import Path

import pandas as pd
from rich.console import Console
from rich.table import Table

from screener_stocks.domain.models import ScreenResult


def render_result(console: Console, result: ScreenResult) -> None:
    console.print(
        f"Profile: [bold]{result.profile_id}[/bold] | Markets: {', '.join(result.markets)} | "
        f"Rows scanned: {result.total_rows} | Rows returned: {result.selected_rows}"
    )
    table = Table(show_lines=False)
    preview_columns = result.columns[:12]
    for column in preview_columns:
        table.add_column(column)
    for row in result.rows[:20]:
        table.add_row(*[str(row.get(column, "")) for column in preview_columns])
    console.print(table)


def export_result(result: ScreenResult, output_dir: Path, format_name: str) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(result.rows)
    exported: list[Path] = []
    if format_name in {"csv", "both"}:
        csv_path = output_dir / f"{result.profile_id}.csv"
        frame.to_csv(csv_path, index=False)
        exported.append(csv_path)
    if format_name in {"json", "both"}:
        json_path = output_dir / f"{result.profile_id}.json"
        frame.to_json(json_path, orient="records", indent=2)
        exported.append(json_path)
    return exported
