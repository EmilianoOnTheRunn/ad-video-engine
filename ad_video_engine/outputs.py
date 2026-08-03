from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import AdSpec, RenderedAd
from .scoring import qa_ad_spec


def posting_copy(ads: list[AdSpec]) -> str:
    sections = ["# Posting Copy\n"]
    for ad in ads:
        sections.append(f"## {ad.id}: {ad.title}")
        sections.append("")
        sections.append(f"Caption: {ad.caption}")
        sections.append("")
        sections.append("Hashtags: " + " ".join(ad.hashtags))
        sections.append("")
        sections.append(f"CTA: {ad.script.split('.')[-2].strip() if '.' in ad.script else ad.script}")
        sections.append("")
    return "\n".join(sections)


def qa_report(ads: list[AdSpec], rendered: list[RenderedAd]) -> str:
    rendered_by_id = {item.ad_id: item for item in rendered}
    lines = ["# QA Report", ""]
    for ad in ads:
        lines.append(f"## {ad.id}")
        lines.append("- Ranking: public demo order (production policy not included)")
        lines.append(f"- Duration: {ad.duration_seconds}s")
        lines.append(f"- Aspect ratio: {ad.aspect_ratio}")
        lines.append(f"- Render: {rendered_by_id.get(ad.id).path if ad.id in rendered_by_id else 'not rendered'}")
        findings = qa_ad_spec(ad.prompt, ad.script)
        if findings:
            lines.append("- Findings:")
            for finding in findings:
                lines.append(f"  - {finding}")
        else:
            lines.append("- Findings: none")
        lines.append("")
    return "\n".join(lines)


def manifest(run_dir: Path, campaign: dict[str, Any], rendered: list[RenderedAd]) -> dict[str, Any]:
    return {
        "run_dir": str(run_dir),
        "selected_ads": [ad["id"] for ad in campaign["selected_ads"]],
        "renders": [item.__dict__ for item in rendered],
        "posting_copy": str(run_dir / "posting_copy.md"),
        "qa_report": str(run_dir / "qa_report.md"),
    }
