from __future__ import annotations

from collections.abc import Protocol

import pandas as pd

from screener_stocks.domain.markets import MarketDefinition
from screener_stocks.domain.models import EnrichmentSpec, PreFilterSpec, ProfileSpec


class MarketDataProvider(Protocol):
    def fetch_market_data(
        self,
        market: MarketDefinition,
        profile: ProfileSpec,
        fields: list[str],
        pre_filters: list[PreFilterSpec],
    ) -> pd.DataFrame: ...


class EnrichmentProvider(Protocol):
    def enrich(
        self,
        market: MarketDefinition,
        profile: ProfileSpec,
        rows: pd.DataFrame,
        spec: EnrichmentSpec,
    ) -> pd.DataFrame: ...
