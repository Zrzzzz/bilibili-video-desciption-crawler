from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

from bili_crawl.crawler import crawl_creator_videos, export_records


def resolve_mid(raw_target: str) -> str:
    stripped = raw_target.strip()
    if stripped.isdigit():
        return stripped

    parsed = urlparse(stripped)
    if parsed.netloc not in {"space.bilibili.com", "www.bilibili.com", "bilibili.com"}:
        raise ValueError(f"Unsupported Bilibili target: {raw_target}")

    path_parts = [part for part in parsed.path.split("/") if part]
    if not path_parts or not path_parts[0].isdigit():
        raise ValueError(f"Could not resolve UP mid from target: {raw_target}")

    return path_parts[0]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Crawl all videos and descriptions for a Bilibili UP account.",
    )
    parser.add_argument(
        "target",
        help="UP numeric mid or a Bilibili space URL such as https://space.bilibili.com/123456/upload/video",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Output path base. If omitted, output/<mid>-videos(.json/.csv) is used.",
    )
    parser.add_argument(
        "--format",
        choices=("json", "csv", "both"),
        default="json",
        help="Export format.",
    )
    parser.add_argument(
        "--user-data-dir",
        default=".playwright/bilibili",
        help="Persistent Chromium profile directory used to save login state.",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run Chromium headlessly. Only works after login state has already been saved.",
    )
    parser.add_argument(
        "--login-timeout",
        type=int,
        default=180,
        help="Seconds to wait for QR login.",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=30,
        help="How many items to request per page from the Bilibili API.",
    )
    return parser


def default_output_base(mid: str) -> Path:
    return Path("output") / f"{mid}-videos"


def run(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        mid = resolve_mid(args.target)
        output_base = Path(args.output) if args.output else default_output_base(mid)

        with sync_playwright() as playwright:
            records = crawl_creator_videos(
                playwright,
                mid=mid,
                user_data_dir=Path(args.user_data_dir),
                headless=args.headless,
                login_timeout_seconds=args.login_timeout,
                page_size=args.page_size,
            )

        output_paths = export_records(records, output_base, args.format)
        print(f"Crawled {len(records)} videos for UP {mid}.")
        for path in output_paths:
            print(f"Wrote {path}")

        return 0
    except (RuntimeError, TimeoutError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


def main() -> int:
    return run()
