from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from app.parser import Conversation


def bucket_key(dt: datetime, period: str, tz: ZoneInfo) -> str:
    local = dt.astimezone(tz)
    if period == "day":
        return local.strftime("%Y-%m-%d")
    if period == "week":
        iso = local.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"
    raise ValueError(f"Unknown period: {period}")


def group_conversations(
    conversations: list[Conversation], period: str, tz: ZoneInfo
) -> dict[str, list[Conversation]]:
    buckets: dict[str, list[Conversation]] = defaultdict(list)
    for c in conversations:
        buckets[bucket_key(c.created_at, period, tz)].append(c)
    return dict(sorted(buckets.items()))
