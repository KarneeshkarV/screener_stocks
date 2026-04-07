import pandas as pd

from screener_stocks.application.engine import ScreeningService
from screener_stocks.domain.markets import MARKET_REGISTRY
from screener_stocks.domain.models import EnrichmentSpec, ProfileSpec, ScreenRequest
from screener_stocks.providers.registry import ProviderRegistry


class FakeMarketDataProvider:
    def fetch_market_data(self, market, profile, fields, pre_filters):
        return pd.DataFrame(
            [
                {
                    "market": market.slug,
                    "symbol": f"{market.slug}:AAA",
                    "exchange": "X",
                    "ticker": "AAA",
                    "company_name": "AAA",
                    "PERFORMANCE_3_MONTHS": 10,
                    "RELATIVE_STRENGTH_INDEX_14": 60,
                    "RELATIVE_VOLUME": 1.2,
                    "RETURN_ON_EQUITY_TTM": 18,
                    "PRICE_EARNINGS_RATIO": 12,
                },
                {
                    "market": market.slug,
                    "symbol": f"{market.slug}:BBB",
                    "exchange": "X",
                    "ticker": "BBB",
                    "company_name": "BBB",
                    "PERFORMANCE_3_MONTHS": -5,
                    "RELATIVE_STRENGTH_INDEX_14": 40,
                    "RELATIVE_VOLUME": 0.8,
                    "RETURN_ON_EQUITY_TTM": 10,
                    "PRICE_EARNINGS_RATIO": 18,
                },
            ]
        )


class FakeEnrichmentProvider:
    def enrich(self, market, profile, rows, spec):
        enriched = rows.copy()
        enriched["summary_market_cap_text"] = "mock"
        return enriched


def build_service() -> ScreeningService:
    registry = ProviderRegistry(
        market_data=FakeMarketDataProvider(),
        enrichment={"openscreener": FakeEnrichmentProvider()},
    )
    return ScreeningService(providers=registry)


def test_scoring_and_post_filter():
    service = build_service()
    profile = ProfileSpec.model_validate(
        {
            "id": "custom",
            "name": "Custom",
            "markets": ["us"],
            "post_filters": [{"left": "PERFORMANCE_3_MONTHS", "operator": "gt", "right": 0}],
            "score": [
                {"field": "RETURN_ON_EQUITY_TTM", "weight": 0.5, "higher_is_better": True},
                {"field": "PRICE_EARNINGS_RATIO", "weight": 0.5, "higher_is_better": False},
            ],
        }
    )
    result = service._score(
        service._apply_post_filters(FakeMarketDataProvider().fetch_market_data(MARKET_REGISTRY["us"], profile, [], []), profile.post_filters),
        profile,
    )
    assert list(result["ticker"]) == ["AAA"]
    assert result.iloc[0]["composite_score"] >= 0


def test_run_screen_with_enrichment(monkeypatch, tmp_path):
    service = build_service()
    profile_path = tmp_path / "profile.yaml"
    profile_path.write_text(
        """
id: custom
name: Custom
markets: [india]
score:
  - field: RETURN_ON_EQUITY_TTM
    weight: 1
enrichment:
  provider: openscreener
  shortlist_limit: 5
  sections: [summary]
"""
    )
    result = service.run_screen(ScreenRequest(profile_id="custom", config_paths=[tmp_path]))
    assert result.profile_id == "custom"
    assert result.rows[0]["summary_market_cap_text"] == "mock"
