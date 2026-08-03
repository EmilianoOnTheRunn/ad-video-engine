from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import asdict
from typing import Any, Protocol

from .errors import PlannerError
from .models import PromotionBrief, ScriptConcept


SYSTEM_CREATIVE_STANDARD = """You are a senior direct-response creative strategist for premium short-form social ads.
Generate cinematic, realistic, high-retention ad concepts for TikTok, Instagram Reels, and YouTube Shorts.
Avoid celebrities, copyrighted characters, IP imitation, medical/legal/financial claims without proof, and vague stock-video prompts.
Return strict JSON only."""


class OllamaPlanner:
    def __init__(self, base_url: str = "http://localhost:11434/v1", model: str = "llama3:latest", timeout: int = 120):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def plan(self, brief: PromotionBrief) -> dict[str, Any]:
        prompt = _planning_prompt(brief)
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_CREATIVE_STANDARD},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "stream": False,
        }
        try:
            request = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise PlannerError(
                "Ollama is required for campaign planning but is not reachable at "
                f"{self.base_url}. Start Ollama and retry."
            ) from exc

        content = raw.get("choices", [{}])[0].get("message", {}).get("content", "")
        data = _extract_json(content)
        return normalize_campaign(brief, data)


class DemoPlanner:
    """Intentionally simple deterministic planner for tests and public dry-runs."""

    def plan(self, brief: PromotionBrief) -> dict[str, Any]:
        pain = brief.pain_points[0]
        proof = brief.proof_points[0]
        themes = [f"Public demo theme {index}: {brief.product_name}" for index in range(1, 11)]
        hooks = [f"Public demo hook {index}: improve {pain}." for index in range(1, 16)]
        concepts = []
        for index in range(6):
            hook = hooks[index]
            concepts.append({
                "id": f"concept_{index + 1:02d}",
                "theme": themes[index],
                "hook": hook,
                "script": (
                    f"{hook} {brief.product_name} helps {brief.target_audience} move from "
                    f"{pain} to a cleaner workflow. {proof}. {brief.offer_or_cta}."
                ),
                "visual_concept": (
                    "Cinematic contrast between a tense manual workflow and a clean modern product-led moment."
                ),
                "seedance_prompt": (
                    f"Vertical 9:16 cinematic ad, realistic lighting, dynamic push-in camera. "
                    f"Show {brief.target_audience} under pressure from {pain}, then transition to calm, "
                    f"premium product-led resolution for {brief.product_name}. Include a subtle final moment "
                    f"that implies: {brief.offer_or_cta}. No logos unless provided, no celebrity, no copyrighted IP."
                ),
                "caption": hook,
                "title": f"{brief.product_name}: {themes[index]}",
                "hashtags": ["#ai", "#business", "#productivity", "#automation", "#growth"],
                "duration_seconds": 10 if index < 3 else 12,
            })
        return normalize_campaign(brief, {"themes": themes, "hooks": hooks, "concepts": concepts})


class ConceptRanker(Protocol):
    def rank(self, brief: PromotionBrief, concepts: list[ScriptConcept]) -> list[ScriptConcept]: ...


class PublicDemoRanker:
    """Preserve model output order without publishing a production ranking policy."""

    def rank(self, brief: PromotionBrief, concepts: list[ScriptConcept]) -> list[ScriptConcept]:
        return concepts


def build_campaign(
    brief: PromotionBrief,
    planner: OllamaPlanner | DemoPlanner,
    ranker: ConceptRanker | None = None,
) -> dict[str, Any]:
    campaign = planner.plan(brief)
    concepts = [
        ScriptConcept(
            id=item["id"],
            theme=item["theme"],
            hook=item["hook"],
            script=item["script"],
            visual_concept=item["visual_concept"],
            seedance_prompt=item["seedance_prompt"],
            caption=item["caption"],
            title=item["title"],
            hashtags=item["hashtags"],
            duration_seconds=item.get("duration_seconds", 10),
        )
        for item in campaign["concepts"]
    ]
    ranked = (ranker or PublicDemoRanker()).rank(brief, concepts)
    ad_specs = [concept.to_ad_spec(i + 1) for i, concept in enumerate(ranked[:3])]
    campaign["concepts"] = [asdict(concept) for concept in ranked]
    campaign["selected_ads"] = [spec.to_dict() for spec in ad_specs]
    return campaign


def normalize_campaign(brief: PromotionBrief, data: dict[str, Any]) -> dict[str, Any]:
    themes = _string_list(data.get("themes"), 10)
    hooks = _string_list(data.get("hooks"), 15)
    concepts = data.get("concepts")
    if not isinstance(concepts, list):
        concepts = []

    fallback = DemoPlanner().plan(brief) if len(concepts) < 6 or len(themes) < 10 or len(hooks) < 15 else None
    if len(themes) < 10:
        themes = (themes + fallback["themes"])[:10]  # type: ignore[index]
    if len(hooks) < 15:
        hooks = (hooks + fallback["hooks"])[:15]  # type: ignore[index]
    if len(concepts) < 6:
        concepts = (concepts + fallback["concepts"])[:6]  # type: ignore[index]

    normalized_concepts = []
    for index, raw in enumerate(concepts[:6], start=1):
        raw = raw if isinstance(raw, dict) else {}
        hook = str(raw.get("hook") or hooks[index - 1]).strip()
        theme = str(raw.get("theme") or themes[index - 1]).strip()
        script = str(raw.get("script") or "").strip()
        if not script:
            script = f"{hook} {brief.product_name} helps {brief.target_audience}. {brief.offer_or_cta}."
        prompt = str(raw.get("seedance_prompt") or raw.get("prompt") or "").strip()
        if not prompt:
            prompt = (
                f"Vertical 9:16 cinematic realistic social ad. {theme}. Dynamic camera movement, premium lighting, "
                f"clear emotional before-and-after story for {brief.product_name}. End with {brief.offer_or_cta}."
            )
        normalized_concepts.append({
            "id": str(raw.get("id") or f"concept_{index:02d}"),
            "theme": theme,
            "hook": hook,
            "script": script,
            "visual_concept": str(raw.get("visual_concept") or theme),
            "seedance_prompt": _sanitize_prompt(prompt, brief),
            "caption": str(raw.get("caption") or hook),
            "title": str(raw.get("title") or f"{brief.product_name}: {theme}"),
            "hashtags": _hashtags(raw.get("hashtags")),
            "duration_seconds": _duration(raw.get("duration_seconds", 10)),
        })

    return {
        "brief": brief.to_dict(),
        "themes": themes[:10],
        "hooks": hooks[:15],
        "concepts": normalized_concepts,
    }


def _planning_prompt(brief: PromotionBrief) -> str:
    return f"""
Create a short-form cinematic ad campaign for this promotion brief:
{json.dumps(brief.to_dict(), indent=2)}

Return this exact JSON shape:
{{
  "themes": ["10 distinct campaign themes"],
  "hooks": ["15 short hooks, each under 14 words"],
  "concepts": [
    {{
      "id": "concept_01",
      "theme": "...",
      "hook": "...",
      "script": "35-85 words, product/offer visible early, CTA at the end",
      "visual_concept": "one sentence",
      "seedance_prompt": "vertical 9:16 cinematic realistic video prompt with camera movement, lighting, action, product context, and no copyrighted IP",
      "caption": "short on-video caption",
      "title": "posting title",
      "hashtags": ["#tag"],
      "duration_seconds": 10
    }}
  ]
}}
Generate exactly 6 concepts. Durations must be one of 5, 6, 8, 10, 12, 15.
"""


def _extract_json(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text).strip()
        text = re.sub(r"```$", "", text).strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PlannerError("Ollama returned non-JSON campaign output. Retry with a stronger local model.") from exc
    if not isinstance(parsed, dict):
        raise PlannerError("Ollama campaign output must be a JSON object.")
    return parsed


def _string_list(value: Any, minimum: int) -> list[str]:
    if not isinstance(value, list):
        return []
    items = [str(item).strip() for item in value if str(item).strip()]
    return items[:minimum]


def _hashtags(value: Any) -> list[str]:
    if not isinstance(value, list):
        return ["#business", "#growth", "#automation"]
    tags = []
    for item in value:
        tag = str(item).strip()
        if not tag:
            continue
        tags.append(tag if tag.startswith("#") else f"#{tag}")
    return tags[:8] or ["#business", "#growth", "#automation"]


def _duration(value: Any) -> int:
    allowed = [5, 6, 8, 10, 12, 15]
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = 10
    parsed = max(5, min(15, parsed))
    return min(allowed, key=lambda item: abs(item - parsed))


def _sanitize_prompt(prompt: str, brief: PromotionBrief) -> str:
    blocked = ["Marvel", "Disney", "Pixar", "Star Wars", "Harry Potter", "Tom Cruise", "Brad Pitt", "Taylor Swift"]
    sanitized = prompt
    for word in blocked:
        sanitized = re.sub(re.escape(word), "original cinematic subject", sanitized, flags=re.IGNORECASE)
    if "9:16" not in sanitized and "vertical" not in sanitized.lower():
        sanitized = "Vertical 9:16. " + sanitized
    if brief.assets:
        sanitized += " Use provided product/brand references only where available; preserve brand consistency."
    return sanitized
