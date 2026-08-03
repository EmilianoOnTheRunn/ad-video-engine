from pathlib import Path

from ad_video_engine.cli import main


def test_cli_skip_render_creates_campaign_package(tmp_path):
    code = main([
        "create",
        "--brief",
        "examples/brief.yaml",
        "--root",
        str(tmp_path),
        "--planner",
        "demo",
        "--provider",
        "mock",
        "--skip-render",
    ])
    assert code == 0
    run_dirs = list((tmp_path / "runs").iterdir())
    assert len(run_dirs) == 1
    run_dir = run_dirs[0]
    assert (run_dir / "brief.yaml").exists()
    assert (run_dir / "campaign.json").exists()
    assert len(list((run_dir / "ad_specs").glob("*.json"))) == 3
    assert (run_dir / "posting_copy.md").exists()
    assert (run_dir / "qa_report.md").exists()
    assert (run_dir / "manifest.json").exists()


def test_cli_mock_render_creates_local_artifacts(tmp_path):
    code = main([
        "create",
        "--brief",
        "examples/brief.yaml",
        "--root",
        str(tmp_path),
        "--planner",
        "demo",
    ])
    assert code == 0
