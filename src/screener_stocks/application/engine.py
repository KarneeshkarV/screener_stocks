from __future__ import annotations

from typing import Any

import pandas as pd

from screener_stocks.application.hooks import load_dataframe_hook
from screener_stocks.domain.fields import RESERVED_COLUMNS, field_enum
from screener_stocks.domain.markets import resolve_markets
from screener_stocks.domain.models import PostFilterSpec, ProfileSpec, ScreenRequest, ScreenResult
from screener_stocks.domain.profile_loader import list_profile_summaries, load_profiles
from screener_stocks.providers.registry import ProviderRegistry, build_provider_registry


class ScreeningService:
    def __init__(self, providers: ProviderRegistry | None = None):
        self.providers = providers or build_provider_registry()

    def list_profiles(self, config_paths: list[Any] | None = None):
        return list_profile_summaries(config_paths)

    def run_screen(self, request: ScreenRequest) -> ScreenResult:
        profiles = load_profiles(request.config_paths)
        try:
            profile = profiles[request.profile_id]
        except KeyError as exc:
            known = ", ".join(sorted(profiles))
            raise KeyError(f"Unknown profile {request.profile_id}. Available: {known}") from exc

        resolved_markets = resolve_markets(request.markets, profile.markets)
        frames = []
        fields = self._collect_required_fields(profile)
        for market in resolved_markets:
            frame = self.providers.market_data.fetch_market_data(
                market=market,
                profile=profile,
                fields=fields,
                pre_filters=profile.pre_filters,
            )
            frames.append(frame)

        combined = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        filtered = self._apply_post_filters(combined, profile.post_filters)
        filtered = self._apply_hooks(filtered, profile)
        scored = self._score(filtered, profile)
        scored = scored.sort_values("composite_score", ascending=not profile.sort_descending, kind="stable")
        if profile.enrichment:
            markets_by_name = {item.slug: item for item in resolved_markets}
            enriched_frames = []
            for market_slug, chunk in scored.groupby("market", sort=False):
                market = markets_by_name[market_slug]
                provider = self.providers.enrichment[profile.enrichment.provider]
                enriched_frames.append(provider.enrich(market, profile, chunk, profile.enrichment))
            scored = pd.concat(enriched_frames, ignore_index=True) if enriched_frames else scored

        limit = request.top_n or profile.limit
        final = scored.head(limit).copy()
        final = final.where(pd.notna(final), None)
        return ScreenResult(
            profile_id=profile.id,
            markets=[item.slug for item in resolved_markets],
            rows=final.to_dict(orient="records"),
            total_rows=len(combined),
            selected_rows=len(final),
            columns=list(final.columns),
        )

    def _collect_required_fields(self, profile: ProfileSpec) -> list[str]:
        fields = set(profile.select_fields)
        fields |= {item.field for item in profile.pre_filters}
        fields |= {item.left for item in profile.post_filters if item.left not in RESERVED_COLUMNS}
        fields |= {item.right_field for item in profile.post_filters if item.right_field}
        fields |= {item.field for item in profile.score_components}
        fields.discard(None)
        required = ["NAME", *sorted(fields)]
        unique = []
        for item in required:
            if item not in unique and item != "NAME":
                unique.append(item)
        return ["NAME", *unique]

    def _apply_post_filters(self, frame: pd.DataFrame, filters: list[PostFilterSpec]) -> pd.DataFrame:
        result = frame.copy()
        for spec in filters:
            left = result[spec.left]
            right = result[spec.right_field] if spec.right_field else spec.right
            if spec.operator == "gt":
                mask = left > right
            elif spec.operator == "gte":
                mask = left >= right
            elif spec.operator == "lt":
                mask = left < right
            elif spec.operator == "lte":
                mask = left <= right
            elif spec.operator == "eq":
                mask = left == right
            elif spec.operator == "ne":
                mask = left != right
            elif spec.operator == "between":
                mask = left.between(spec.values[0], spec.values[1])
            elif spec.operator == "in":
                mask = left.isin(spec.values)
            else:
                raise ValueError(f"Unsupported post filter operator: {spec.operator}")
            result = result.loc[mask].copy()
        return result

    def _apply_hooks(self, frame: pd.DataFrame, profile: ProfileSpec) -> pd.DataFrame:
        result = frame.copy()
        for hook_path in profile.python_hooks.dataframe:
            hook = load_dataframe_hook(hook_path, profile.source_path)
            result = hook(result)
        return result

    def _score(self, frame: pd.DataFrame, profile: ProfileSpec) -> pd.DataFrame:
        result = frame.copy()
        if result.empty:
            result["composite_score"] = pd.Series(dtype=float)
            return result
        result["composite_score"] = 0.0
        total_weight = 0.0
        for component in profile.score_components:
            series = pd.to_numeric(result[component.field], errors="coerce")
            if component.transform == "rank":
                ranked = series.rank(pct=True, method="average")
                normalized = ranked.fillna(0.0)
            else:
                min_value = series.min()
                max_value = series.max()
                if pd.isna(min_value) or pd.isna(max_value) or max_value == min_value:
                    normalized = pd.Series(0.5, index=series.index)
                else:
                    normalized = (series - min_value) / (max_value - min_value)
                    normalized = normalized.fillna(0.0)
            if not component.higher_is_better:
                normalized = 1.0 - normalized
            result[f"score_{component.field.lower()}"] = normalized
            result["composite_score"] += normalized * component.weight
            total_weight += component.weight
        if total_weight:
            result["composite_score"] = result["composite_score"] / total_weight
        return result.sort_values("composite_score", ascending=False, kind="stable")

