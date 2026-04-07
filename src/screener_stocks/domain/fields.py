from __future__ import annotations

from collections.abc import Iterable

from tvscreener import StockField


RESERVED_COLUMNS = {"symbol", "ticker", "exchange", "company_name", "market", "composite_score"}


def field_enum(name: str) -> StockField:
    try:
        return StockField[name]
    except KeyError as exc:
        raise KeyError(f"Unknown tvscreener stock field: {name}") from exc


def field_label(name: str) -> str:
    return field_enum(name).label


def field_labels(names: Iterable[str]) -> dict[str, str]:
    return {name: field_label(name) for name in names}

