from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from screener_stocks.domain.models import ProfileSpec, ProfileSummary


def _read_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Profile file must contain a mapping: {path}")
    return data


def _merge(base: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in incoming.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        elif isinstance(value, list) and isinstance(merged.get(key), list):
            merged[key] = [*merged[key], *value]
        else:
            merged[key] = value
    return merged


def _load_profile_data(path: Path, seen: set[Path] | None = None) -> dict[str, Any]:
    seen = seen or set()
    path = path.resolve()
    if path in seen:
        raise ValueError(f"Cyclic profile import detected: {path}")
    seen.add(path)
    try:
        data = _read_yaml(path)
        merged: dict[str, Any] = {}
        for import_path in data.get("imports", []):
            child = (path.parent / import_path).resolve()
            merged = _merge(merged, _load_profile_data(child, seen))
        merged = _merge(merged, {k: v for k, v in data.items() if k != "imports"})
        return merged
    finally:
        seen.remove(path)


def discover_profile_files(config_paths: list[Path] | None = None) -> list[Path]:
    package_profiles = Path(__file__).resolve().parent.parent / "profiles"
    candidates = [package_profiles]
    if config_paths:
        candidates.extend(config_paths)

    result: list[Path] = []
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate.is_dir():
            result.extend(sorted(candidate.glob("*.yaml")))
            result.extend(sorted(candidate.glob("*.yml")))
        elif candidate.suffix in {".yaml", ".yml"}:
            result.append(candidate)
    unique: dict[Path, None] = {}
    for path in result:
        unique[path] = None
    return list(unique.keys())


def load_profiles(config_paths: list[Path] | None = None) -> dict[str, ProfileSpec]:
    profiles: dict[str, ProfileSpec] = {}
    for path in discover_profile_files(config_paths):
        data = _load_profile_data(path)
        if "id" not in data:
            continue
        profile = ProfileSpec.model_validate({**data, "source_path": path})
        profiles[profile.id] = profile
    return profiles


def list_profile_summaries(config_paths: list[Path] | None = None) -> list[ProfileSummary]:
    profiles = load_profiles(config_paths)
    return [
        ProfileSummary(
            id=profile.id,
            name=profile.name,
            description=profile.description,
            markets=profile.markets,
            source_path=str(profile.source_path) if profile.source_path else None,
        )
        for profile in sorted(profiles.values(), key=lambda item: item.id)
    ]
