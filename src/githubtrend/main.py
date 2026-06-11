from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config
from .pipeline import fetch_and_store, generate_drafts, rank_candidates


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Chinese X/Twitter drafts from GitHub Trending.")
    parser.add_argument("--config", default="config.yaml", help="Path to config file.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    fetch_parser = subparsers.add_parser("fetch", help="Fetch GitHub Trending repositories.")
    fetch_parser.add_argument("--language", default=None)
    fetch_parser.add_argument("--limit", type=int, default=25)

    rank_parser = subparsers.add_parser("rank", help="Show ranked candidate repositories.")
    rank_parser.add_argument("--limit", type=int, default=10)
    rank_parser.add_argument("--include-drafted", action="store_true")

    draft_parser = subparsers.add_parser("draft", help="Generate drafts from stored candidates.")
    draft_parser.add_argument("--top", type=int, default=None)

    run_parser = subparsers.add_parser("run", help="Fetch, rank, and generate drafts.")
    run_parser.add_argument("--language", default=None)
    run_parser.add_argument("--top", type=int, default=None)
    run_parser.add_argument("--limit", type=int, default=25)

    args = parser.parse_args()
    config = load_config(Path(args.config))

    if args.command == "fetch":
        languages = [args.language] if args.language else config.languages
        for language in languages:
            saved = fetch_and_store(config, language=language or "", limit=args.limit)
            print(f"Fetched {len(saved)} repositories for language={language or 'all'}")
        return

    if args.command == "rank":
        candidates = rank_candidates(config, limit=args.limit, include_drafted=args.include_drafted)
        for index, repo in enumerate(candidates, start=1):
            print(f"{index:02d}. {repo.repo} score={repo.score} stars={repo.stars} today={repo.stars_today}")
            if repo.description:
                print(f"    {repo.description}")
        return

    if args.command == "draft":
        output_dirs = generate_drafts(config, top=args.top or config.top)
        for path in output_dirs:
            print(path)
        return

    if args.command == "run":
        languages = [args.language] if args.language else config.languages
        for language in languages:
            saved = fetch_and_store(config, language=language or "", limit=args.limit)
            print(f"Fetched {len(saved)} repositories for language={language or 'all'}")
        output_dirs = generate_drafts(config, top=args.top or config.top)
        for path in output_dirs:
            print(path)


if __name__ == "__main__":
    main()

