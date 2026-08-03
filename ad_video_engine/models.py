from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

from .errors import BriefValidationError


REQUIRED_BRIEF_FIELDS = {
    "product_name": "product/company name",
    "product_description": "product description",
    "target_audience": "target audience",
    "offer_or_cta": "offer or CTA",
    "pain_points": "key pain points",
    "proof_points": "proof points",
    "brand_tone": "brand tone",
}


@dataclass
class PromotionBrief:
    product_name: str
    product_description: str
    target_audience: str
    offer_or_cta: str
    pain_points: list[str]
    proof_points: list[str]
    brand_tone: str
    assets: dict[str, list[str]] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PromotionBrief":
        missing = [
            label
            for key, label in REQUIRED_BRIEF_FIELDS.items()
            if not data.get(key)
        ]
        if missing:
            raise BriefValidationError(
                "Promotion brief is missing required fields: " + ", ".join(missing)
            )

        pain_points = _coerce_list(data["pain_points"], "pain_points")
        proof_points = _coerce_list(data["proof_points"], "proof_points")
        if not pain_points:
            raise BriefValidationError("Promotion brief must include at least one pain point.")
        if not proof_points:
            raise BriefValidationError("Promotion brief must include at least one proof point.")

        return cls(
            product_name=str(data["product_name"]).strip(),
            product_description=str(data["product_description"]).strip(),
            target_audience=str(data["target_audience"]).strip(),
            offer_or_cta=str(data["offer_or_cta"]).strip(),
            pain_points=pain_points,
            proof_points=proof_points,
            brand_tone=str(data["brand_tone"]).strip(),
            assets=_coerce_assets(data.get("assets") or {}),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScriptConcept:
    id: str
    theme: str
    hook: str
    script: str
    visual_concept: str
    seedance_prompt: str
    caption: str
    title: str
    hashtags: list[str]
    duration_seconds: int = 15
    score: float = 0.0
    score_breakdown: dict[str, float] = field(default_factory=dict)

    def to_ad_spec(self, index: int) -> "AdSpec":
        return AdSpec(
            id=f"ad_{index:02d}",
            source_concept_id=self.id,
            theme=self.theme,
            hook=self.hook,
            script=self.script,
            prompt=self.seedance_prompt,
            caption=self.caption,
            title=self.title,
            hashtags=self.hashtags,
            duration_seconds=_clamp_duration(self.duration_seconds),
            score=round(self.score, 3),
            score_breakdown=self.score_breakdown,
        )


@dataclass
class AdSpec:
    id: str
    source_concept_id: str
    theme: str
    hook: str
    script: str
    prompt: str
    caption: str
    title: str
    hashtags: list[str]
    duration_seconds: int
    score: float
    score_breakdown: dict[str, float]
    aspect_ratio: str = "9:16"
    resolution: str = "720p"
    platform: str = "tiktok_reels_shorts"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RenderedAd:
    ad_id: str
    path: str
    provider: str
    source_url: str | None = None


def _coerce_list(value: Any, field_name: str) -> list[str]:
    if isinstance(value, str):
        items = [line.strip("- ").strip() for line in value.splitlines()]
    elif isinstance(value, list):
        items = [str(item).strip() for item in value]
    else:
        raise BriefValidationError(f"{field_name} must be a list or newline-separated string.")
    return [item for item in items if item]


def _coerce_assets(value: Any) -> dict[str, list[str]]:
    if not isinstance(value, dict):
        raise BriefValidationError("assets must be a mapping of asset type to paths.")
    assets: dict[str, list[str]] = {}
    for key, raw_items in value.items():
        items = _coerce_list(raw_items, f"assets.{key}") if raw_items else []
        assets[str(key)] = items
    return assets


def _clamp_duration(value: int) -> int:
    allowed = [5, 6, 8, 10, 12, 15]
    value = max(5, min(15, int(value)))
    return min(allowed, key=lambda option: abs(option - value))


def assert_asset_paths_exist(brief: PromotionBrief, brief_path: Path) -> None:
    base = brief_path.parent
    missing: list[str] = []
    for paths in brief.assets.values():
        for raw_path in paths:
            path = Path(raw_path)
            candidate = path if path.is_absolute() else base / path
            if not candidate.exists():
                missing.append(raw_path)
    if missing:
        raise BriefValidationError("Asset files not found: " + ", ".join(missing))
