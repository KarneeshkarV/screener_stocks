from pathlib import Path

from screener_stocks.domain.profile_loader import discover_profile_files, load_profiles


def test_builtin_profiles_are_discovered():
    profiles = load_profiles()
    assert "quality_momentum" in profiles
    assert "value_quality" in profiles
    assert any(
        item.right_field == "EXPONENTIAL_MOVING_AVERAGE_200"
        for item in profiles["quality_momentum"].post_filters
    )


def test_external_profile_imports(tmp_path: Path):
    base = tmp_path / "base.yaml"
    base.write_text(
        """
name: Shared
select_fields:
  - VOLUME
"""
    )
    profile = tmp_path / "custom.yaml"
    profile.write_text(
        """
id: custom
name: Custom
markets: [us]
imports: [base.yaml]
score:
  - field: VOLUME
    weight: 1
"""
    )
    loaded = load_profiles([tmp_path])
    assert loaded["custom"].select_fields == ["VOLUME"]
    assert profile in discover_profile_files([tmp_path])
