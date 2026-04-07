from __future__ import annotations

from typing import Any

import pandas as pd
from openscreener import BatchStock

from screener_stocks.domain.markets import MarketDefinition
from screener_stocks.domain.models import EnrichmentSpec, ProfileSpec


def _flatten(data: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in data.items():
        name = f"{prefix}{key}" if prefix else key
        if isinstance(value, dict):
            result.update(_flatten(value, f"{name}_"))
        else:
            result[name] = value
    return result


class OpenScreenerEnrichmentProvider:
    def enrich(
        self,
        market: MarketDefinition,
        profile: ProfileSpec,
        rows: pd.DataFrame,
        spec: EnrichmentSpec,
    ) -> pd.DataFrame:
        if rows.empty or not market.openscreener_supported:
            return rows

        shortlist = rows.head(spec.shortlist_limit).copy()
        batch = BatchStock(
            symbols=shortlist["ticker"].astype(str).tolist(),
            consolidated=spec.consolidated,
        )
        payload = batch.fetch(spec.sections)
        by_symbol: dict[str, dict[str, Any]] = {}
        for symbol, sections in payload.items():
            flat: dict[str, Any] = {}
            if isinstance(sections, dict):
                for section_name, section_data in sections.items():
                    if isinstance(section_data, dict):
                        flat.update(_flatten(section_data, f"{section_name}_"))
            by_symbol[str(symbol).upper()] = flat

        enriched_rows = []
        for _, row in shortlist.iterrows():
            extra = by_symbol.get(str(row["ticker"]).upper(), {})
            enriched_rows.append({**row.to_dict(), **extra, "enrichment_provider": spec.provider})
        enriched = pd.DataFrame(enriched_rows)
        untouched = rows.iloc[len(enriched):].copy()
        if not untouched.empty:
            untouched["enrichment_provider"] = None
        return pd.concat([enriched, untouched], ignore_index=True, sort=False)
