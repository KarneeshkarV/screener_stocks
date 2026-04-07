from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class PreFilterSpec(BaseModel):
    field: str
    operator: Literal["gt", "gte", "lt", "lte", "eq", "ne", "between", "in"]
    value: Any | None = None
    values: list[Any] | None = None

    @model_validator(mode="after")
    def validate_values(self) -> "PreFilterSpec":
        if self.operator == "between":
            if not self.values or len(self.values) != 2:
                raise ValueError("between filters require exactly two values")
        elif self.operator == "in":
            if not self.values:
                raise ValueError("in filters require one or more values")
        elif self.value is None:
            raise ValueError(f"{self.operator} filters require a value")
        return self


class PostFilterSpec(BaseModel):
    left: str
    operator: Literal["gt", "gte", "lt", "lte", "eq", "ne", "between", "in"]
    right: Any | None = None
    right_field: str | None = None
    values: list[Any] | None = None

    @model_validator(mode="after")
    def validate_operands(self) -> "PostFilterSpec":
        if self.operator == "between":
            if not self.values or len(self.values) != 2:
                raise ValueError("between filters require exactly two values")
        elif self.operator == "in":
            if not self.values:
                raise ValueError("in filters require one or more values")
        elif self.right is None and self.right_field is None:
            raise ValueError("post filters require right or right_field")
        return self


class ScoreComponent(BaseModel):
    field: str
    weight: float = 1.0
    higher_is_better: bool = True
    transform: Literal["minmax", "rank"] = "minmax"


class EnrichmentSpec(BaseModel):
    provider: Literal["openscreener"]
    shortlist_limit: int = 25
    sections: list[str] = Field(default_factory=lambda: ["summary", "ratios"])
    required_fields: list[str] = Field(default_factory=list)
    consolidated: bool = False


class PythonHooks(BaseModel):
    dataframe: list[str] = Field(default_factory=list)


class ProfileSpec(BaseModel):
    id: str
    name: str
    description: str = ""
    markets: list[str]
    imports: list[str] = Field(default_factory=list)
    select_fields: list[str] = Field(default_factory=list)
    pre_filters: list[PreFilterSpec] = Field(default_factory=list)
    post_filters: list[PostFilterSpec] = Field(default_factory=list)
    score_components: list[ScoreComponent] = Field(default_factory=list, alias="score")
    sort_descending: bool = True
    limit: int = 50
    enrichment: EnrichmentSpec | None = None
    python_hooks: PythonHooks = Field(default_factory=PythonHooks)
    source_path: Path | None = None

    model_config = {"populate_by_name": True}

    @field_validator("id")
    @classmethod
    def normalize_id(cls, value: str) -> str:
        return value.strip()

    @field_validator("markets")
    @classmethod
    def non_empty_markets(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("profiles require at least one market")
        return [item.lower() for item in value]


class ProfileSummary(BaseModel):
    id: str
    name: str
    description: str
    markets: list[str]
    source_path: str | None = None


class ScreenRequest(BaseModel):
    profile_id: str
    markets: list[str] | None = None
    top_n: int | None = None
    config_paths: list[Path] = Field(default_factory=list)


class ScreenResult(BaseModel):
    profile_id: str
    markets: list[str]
    rows: list[dict[str, Any]]
    total_rows: int
    selected_rows: int
    columns: list[str]
