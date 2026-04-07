from __future__ import annotations

from dataclasses import dataclass

from tvscreener import Market


@dataclass(frozen=True, slots=True)
class MarketDefinition:
    slug: str
    tv_market: Market
    openscreener_supported: bool = False


MARKET_REGISTRY: dict[str, MarketDefinition] = {
    "us": MarketDefinition(slug="us", tv_market=Market.AMERICA),
    "india": MarketDefinition(
        slug="india",
        tv_market=Market.INDIA,
        openscreener_supported=True,
    ),
}


def resolve_markets(requested: list[str] | None, profile_markets: list[str]) -> list[MarketDefinition]:
    if requested:
        requested_normalized = [item.lower() for item in requested]
        if "all" in requested_normalized:
            requested_normalized = profile_markets
        resolved = [MARKET_REGISTRY[item] for item in requested_normalized]
        return resolved
    return [MARKET_REGISTRY[item] for item in profile_markets]
