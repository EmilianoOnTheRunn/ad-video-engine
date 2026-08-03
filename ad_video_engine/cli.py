from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .errors import AdGenError
from .io import copy_brief, create_run_dir, load_brief, write_json
from .models import AdSpec, assert_asset_paths_exist
from .outputs import manifest, posting_copy, qa_report
from .planner import DemoPlanner, OllamaPlanner, build_campaign
from .providers import provider_from_name


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            return create(args)
        parser.error("Unknown command")
    except AdGenError as exc:
        print(f"adgen: error: {exc}", file=sys.stderr)
        return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="adgen", description="Create cinematic social ad videos from promotion briefs.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser("create", help="Generate a campaign and render ads.")
    create_parser.add_argument("--brief", required=True, type=Path, help="Path to promotion brief YAML.")
    create_parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project root containing runs/ output.")
    create_parser.add_argument("--planner", choices=["ollama", "demo"], default="ollama", help="Planning backend.")
    create_parser.add_argument("--ollama-base-url", default="http://localhost:11434/v1", help="OpenAI-compatible Ollama base URL.")
    create_parser.add_argument("--ollama-model", default="llama3:latest", help="Ollama model for planning.")
    create_parser.add_argument("--provider", choices=["mock"], default="mock", help="Public-edition render adapter.")
    create_parser.add_argument("--skip-render", action="store_true", help="Write campaign/ad specs without rendering videos.")
    create_parser.add_argument("--no-asset-check", action="store_true", help="Do not verify optional asset paths exist.")
    return parser


def create(args: argparse.Namespace) -> int:
    brief_path = args.brief.expanduser().resolve()
    if not brief_path.exists():
        raise AdGenError(f"Brief file not found: {brief_path}")

    brief = load_brief(brief_path)
    if not args.no_asset_check:
        assert_asset_paths_exist(brief, brief_path)

    run_dir = create_run_dir(args.root.resolve(), brief.product_name)
    copy_brief(brief_path, run_dir)

    planner = (
        OllamaPlanner(base_url=args.ollama_base_url, model=args.ollama_model)
        if args.planner == "ollama"
        else DemoPlanner()
    )
    campaign = build_campaign(brief, planner)
    write_json(run_dir / "campaign.json", campaign)

    ad_specs = [
        AdSpec(**raw)
        for raw in campaign["selected_ads"]
    ]
    for spec in ad_specs:
        write_json(run_dir / "ad_specs" / f"{spec.id}.json", spec.to_dict())

    rendered = []
    if not args.skip_render:
        provider = provider_from_name(args.provider)
        for spec in ad_specs:
            rendered.append(provider.render(spec, run_dir / "renders"))

    (run_dir / "posting_copy.md").write_text(posting_copy(ad_specs), encoding="utf-8")
    (run_dir / "qa_report.md").write_text(qa_report(ad_specs, rendered), encoding="utf-8")
    write_json(run_dir / "manifest.json", manifest(run_dir, campaign, rendered))

    print(f"Run complete: {run_dir}")
    for item in rendered:
        print(f"Rendered {item.ad_id}: {item.path}")
    if args.skip_render:
        print("Render skipped. Ad specs are ready for paid rendering.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
