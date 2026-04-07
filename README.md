# Screener Stocks

Modular stock screener for full-market scans across US and India, with room to add more markets and future HTTP adapters without changing the screening engine.

## Features

- `uv`-managed Python project with a CLI-first interface.
- Core domain and application layers separated from CLI rendering.
- Whole-market scans driven by `tvscreener`.
- Config-based profiles with YAML imports and optional local Python dataframe hooks.
- Technical and fundamental filters, weighted scoring, and CSV/JSON exports.
- Optional `openscreener` enrichment for India shortlists.

## Install

```bash
uv sync
```

For optional India enrichment:

```bash
uv sync --extra india-enrichment
uv run playwright install chromium
```

## Usage

List profiles:

```bash
uv run screener profiles list
```

Run a built-in profile:

```bash
uv run screener run --profile quality_momentum --market us --top 20 --format both --out outputs
```

Load custom profile directories or files:

```bash
uv run screener run --config ./profiles --profile my_profile
```

If `--profile` is omitted, the CLI prompts for a built-in or discovered profile.

## Profile Format

```yaml
id: quality_momentum
name: Quality Momentum
markets: [us, india]
imports: [base_quality.yaml]
select_fields:
  - MONTH_PERFORMANCE_3
pre_filters:
  - field: RELATIVE_STRENGTH_INDEX_14
    operator: between
    values: [45, 75]
post_filters:
  - left: PRICE
    operator: gt
    right_field: EXPONENTIAL_MOVING_AVERAGE_20
  - left: MONTH_PERFORMANCE_3
    operator: gt
    right: 0
score:
  - field: RETURN_ON_EQUITY_TTM
    weight: 0.5
    higher_is_better: true
python_hooks:
  dataframe:
    - custom_metrics:add_columns
enrichment:
  provider: openscreener
  shortlist_limit: 10
  sections: [summary, ratios]
```

## Architecture

- `domain`: schemas, markets, field helpers, and profile loading.
- `application`: screening orchestration and custom hooks.
- `providers`: `tvscreener` and optional `openscreener` adapters.
- `interfaces`: CLI and export rendering.

This keeps the screening engine reusable so an HTTP layer can be added later by calling the same `ScreeningService`.

Built-in profiles also include a base trend filter that requires price above the available 20/50/100/200 EMAs. `tvscreener` does not expose exact 21/55 day moving-average fields, so this is the closest available approximation in the current provider.
