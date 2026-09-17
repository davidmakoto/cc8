from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from anthropic import Anthropic

from app.grouping import group_conversations
from app.parser import parse_export
from app.summarizer import summarize_bucket

DEFAULT_MODEL = "claude-sonnet-5"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("export_path", help="Path to claude.ai export .zip or conversations.json")
    ap.add_argument("--period", choices=["day", "week"], required=True)
    ap.add_argument("--date", help="Only summarize the bucket containing this date (YYYY-MM-DD)")
    ap.add_argument("--tz", default="UTC", help="IANA timezone for bucketing (default: UTC)")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--max-chars-per-convo", type=int, default=4000)
    ap.add_argument("--out-dir", help="Write one markdown file per bucket here instead of stdout")
    args = ap.parse_args(argv)

    if "ANTHROPIC_API_KEY" not in os.environ:
        print("ANTHROPIC_API_KEY is not set", file=sys.stderr)
        return 1

    tz = ZoneInfo(args.tz)
    conversations = parse_export(args.export_path)
    if not conversations:
        print("No conversations parsed from export — check the export format (see README).", file=sys.stderr)
        return 1

    buckets = group_conversations(conversations, args.period, tz)

    if args.date:
        from app.grouping import bucket_key
        from datetime import datetime

        target = bucket_key(datetime.fromisoformat(args.date).replace(tzinfo=tz), args.period, tz)
        buckets = {k: v for k, v in buckets.items() if k == target}
        if not buckets:
            print(f"No conversations found for {target}", file=sys.stderr)
            return 1

    client = Anthropic()
    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    for label, convos in buckets.items():
        summary = summarize_bucket(client, label, convos, args.model, args.max_chars_per_convo)
        if out_dir:
            (out_dir / f"{label}.md").write_text(f"# {label}\n\n{summary}\n")
        else:
            print(f"\n=== {label} ({len(convos)} conversations) ===\n")
            print(summary)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
