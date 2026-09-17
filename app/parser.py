"""Parse a claude.ai data export (.zip or extracted conversations.json).

The export schema is not publicly documented/versioned, so this is
defensive: it accepts a few field-name variants and skips anything it
can't make sense of rather than crashing on one malformed conversation.
"""
from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class Conversation:
    uuid: str
    name: str
    created_at: datetime
    turns: list[str] = field(default_factory=list)  # "human: ..." / "assistant: ..."


def _parse_ts(raw: str) -> datetime:
    # Export timestamps are ISO 8601; normalize "Z" for fromisoformat.
    ts = raw.replace("Z", "+00:00")
    dt = datetime.fromisoformat(ts)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _extract_text(message: dict) -> str:
    if isinstance(message.get("text"), str) and message["text"]:
        return message["text"]
    content = message.get("content")
    if isinstance(content, list):
        parts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
        return "\n".join(p for p in parts if p)
    return ""


def _load_raw_conversations(export_path: Path) -> list[dict]:
    if export_path.suffix == ".zip":
        with zipfile.ZipFile(export_path) as zf:
            candidates = [n for n in zf.namelist() if n.endswith("conversations.json")]
            if not candidates:
                raise ValueError(
                    f"No conversations.json found in {export_path}. "
                    f"Contents: {zf.namelist()}"
                )
            with zf.open(candidates[0]) as f:
                data = json.load(f)
    else:
        data = json.loads(export_path.read_text())

    if isinstance(data, dict) and "conversations" in data:
        data = data["conversations"]
    if not isinstance(data, list):
        raise ValueError("Expected conversations.json to contain a list of conversations")
    return data


def parse_export(export_path: str | Path) -> list[Conversation]:
    export_path = Path(export_path)
    raw = _load_raw_conversations(export_path)

    conversations: list[Conversation] = []
    for c in raw:
        try:
            created_at = _parse_ts(c["created_at"])
        except (KeyError, ValueError):
            continue  # can't bucket a conversation with no usable timestamp

        messages = c.get("chat_messages") or c.get("messages") or []
        turns = []
        for m in messages:
            sender = m.get("sender") or m.get("role") or "unknown"
            text = _extract_text(m)
            if text:
                turns.append(f"{sender}: {text}")

        conversations.append(
            Conversation(
                uuid=c.get("uuid", ""),
                name=c.get("name") or "(untitled)",
                created_at=created_at,
                turns=turns,
            )
        )
    return conversations
