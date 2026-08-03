from __future__ import annotations

import re

FORBIDDEN_PATTERNS = [
    r"\bmarvel\b",
    r"\bdisney\b",
    r"\bpixar\b",
    r"\bstar wars\b",
    r"\bharry potter\b",
    r"\btom cruise\b",
    r"\bbrad pitt\b",
    r"\btaylor swift\b",
    r"\bin the style of\b",
]


def qa_ad_spec(prompt: str, script: str) -> list[str]:
    text = f"{prompt}\n{script}".lower()
    findings = []
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, text):
            findings.append(f"Potential unsafe/copyright/IP imitation phrase: {pattern}")
    if len(script.split()) < 18:
        findings.append("Script may be too short to carry a complete ad narrative.")
    if "cta" in prompt.lower():
        findings.append("Prompt contains literal 'CTA'; replace with natural call-to-action wording.")
    return findings
