from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from .models import PromotionBrief


def load_brief(path: Path) -> PromotionBrief:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError("Brief YAML must contain a mapping.")
    return PromotionBrief.from_dict(data)


def write_yaml(path: Path, data: dict[str, Any]) -> None:
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return slug[:60] or "campaign"


def create_run_dir(root: Path, product_name: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = root / "runs" / f"{timestamp}-{slugify(product_name)}"
    (run_dir / "ad_specs").mkdir(parents=True, exist_ok=False)
    (run_dir / "renders").mkdir(parents=True, exist_ok=True)
    return run_dir


def copy_brief(source: Path, target_dir: Path) -> Path:
    target = target_dir / "brief.yaml"
    shutil.copyfile(source, target)
    return target
