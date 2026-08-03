from pathlib import Path

import pytest

from ad_video_engine.errors import BriefValidationError
from ad_video_engine.io import load_brief


def test_loads_example_brief():
    brief = load_brief(Path("examples/brief.yaml"))
    assert brief.product_name == "Northstar Workflow"
    assert brief.pain_points
    assert brief.proof_points


def test_rejects_missing_required_fields(tmp_path):
    path = tmp_path / "brief.yaml"
    path.write_text("product_name: Test\n", encoding="utf-8")
    with pytest.raises(BriefValidationError):
        load_brief(path)
