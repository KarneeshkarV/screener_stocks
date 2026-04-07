from __future__ import annotations

from dataclasses import dataclass

from screener_stocks.providers.openscreener_provider import OpenScreenerEnrichmentProvider
from screener_stocks.providers.tvscreener_provider import TVScreenerProvider


@dataclass(slots=True)
class ProviderRegistry:
    market_data: TVScreenerProvider
    enrichment: dict[str, OpenScreenerEnrichmentProvider]


def build_provider_registry() -> ProviderRegistry:
    return ProviderRegistry(
        market_data=TVScreenerProvider(),
        enrichment={"openscreener": OpenScreenerEnrichmentProvider()},
    )
