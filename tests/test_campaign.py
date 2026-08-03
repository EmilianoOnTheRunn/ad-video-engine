from pathlib import Path

from ad_video_engine.io import load_brief
from ad_video_engine.planner import DemoPlanner, build_campaign


def test_build_campaign_selects_three_ads():
    brief = load_brief(Path("examples/brief.yaml"))
    campaign = build_campaign(brief, DemoPlanner())
    assert len(campaign["themes"]) == 10
    assert len(campaign["hooks"]) == 15
    assert len(campaign["concepts"]) == 6
    assert len(campaign["selected_ads"]) == 3
    for ad in campaign["selected_ads"]:
        assert ad["aspect_ratio"] == "9:16"
        assert 5 <= ad["duration_seconds"] <= 15
        assert ad["score"] == 0
