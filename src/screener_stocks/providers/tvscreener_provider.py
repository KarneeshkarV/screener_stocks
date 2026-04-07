from __future__ import annotations

import pandas as pd
from tvscreener import StockField, StockScreener

from screener_stocks.domain.fields import field_enum
from screener_stocks.domain.markets import MarketDefinition
from screener_stocks.domain.models import PreFilterSpec, ProfileSpec

_OPERATOR_MAP = {
    "gt": lambda field, value: field > value,
    "gte": lambda field, value: field >= value,
    "lt": lambda field, value: field < value,
    "lte": lambda field, value: field <= value,
    "eq": lambda field, value: field == value,
    "ne": lambda field, value: field != value,
    "between": lambda field, values: field.between(values[0], values[1]),
    "in": lambda field, values: field.isin(values),
}


class TVScreenerProvider:
    def __init__(self, page_size: int = 500):
        self.page_size = page_size

    def fetch_market_data(
        self,
        market: MarketDefinition,
        profile: ProfileSpec,
        fields: list[str],
        pre_filters: list[PreFilterSpec],
    ) -> pd.DataFrame:
        screener = StockScreener()
        screener.set_markets(market.tv_market)
        screener.select(*[field_enum(item) for item in fields])
        for filter_spec in pre_filters:
            condition = self._condition(filter_spec)
            screener.where(condition)
        first_page = screener.set_range(0, self.page_size).get()
        pages = [self._normalize(first_page, market)]
        if len(first_page) < self.page_size:
            return pages[0]

        idx = 1
        while True:
            start = idx * self.page_size
            end = start + self.page_size
            page = screener.set_range(start, end).get()
            if page.empty:
                break
            pages.append(self._normalize(page, market))
            if len(page) < self.page_size:
                break
            idx += 1
        return pd.concat(pages, ignore_index=True)

    def _condition(self, spec: PreFilterSpec):
        field = field_enum(spec.field)
        value = spec.values if spec.operator in {"between", "in"} else spec.value
        return _OPERATOR_MAP[spec.operator](field, value)

    def _normalize(self, df: pd.DataFrame, market: MarketDefinition) -> pd.DataFrame:
        frame = df.copy()
        if "Symbol" not in frame.columns:
            raise ValueError("TradingView response did not contain Symbol column")
        symbol_parts = frame["Symbol"].str.split(":", n=1, expand=True)
        frame["exchange"] = symbol_parts[0]
        frame["ticker"] = symbol_parts[1].fillna(frame["Symbol"])
        frame["symbol"] = frame["Symbol"]
        frame["market"] = market.slug
        rename_map: dict[str, str] = {
            "Name": "company_name",
        }
        for field in StockField:
            if field.label in frame.columns and field.name != "NAME":
                rename_map[field.label] = field.name
        normalized = frame.rename(columns=rename_map)
        if "company_name" not in normalized.columns:
            normalized["company_name"] = normalized["ticker"]
        ordered = ["market", "symbol", "exchange", "ticker", "company_name"]
        hidden = {"Update Mode", "Symbol", "NAME"}
        remaining = [column for column in normalized.columns if column not in hidden | set(ordered)]
        return normalized[ordered + remaining]
