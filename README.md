# claude-convo-summaries

Summarizes your claude.ai conversation history by day and by week, using
Claude's own data export (Settings → Account → Export Data on claude.ai —
this is a manual, on-demand export; there is no API to trigger it).

## Input format (inferred, verify against your own export)

claude.ai's export is a `.zip` containing a `conversations.json` array.
This tool was written against the commonly reported shape:

```json
[
  {
    "uuid": "...",
    "name": "...",
    "created_at": "2026-09-01T12:00:00Z",
    "updated_at": "...",
    "chat_messages": [
      {
        "uuid": "...",
        "sender": "human" | "assistant",
        "created_at": "2026-09-01T12:00:05Z",
        "text": "...",
        "content": [{"type": "text", "text": "..."}]
      }
    ]
  }
]
```

(inferred) — I have not verified this against a live export in this
session. `parser.py` is defensive about missing/renamed fields
(`text` vs `content[].text`, `chat_messages` vs `messages`), but if your
export differs, run `python -m app.parser path/to/export.zip --debug`
first to inspect what actually got extracted before trusting summaries.

## Setup

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
```

## Usage

```bash
# Daily summaries for every day present in the export
python -m app.cli export.zip --period day

# Weekly summaries (ISO week, UTC)
python -m app.cli export.zip --period week

# A specific day only
python -m app.cli export.zip --period day --date 2026-09-15

# Write markdown files instead of stdout
python -m app.cli export.zip --period day --out-dir ./summaries
```

## Notes / tradeoffs

- Bucketing uses each conversation's `created_at` in UTC. If you want
  local-timezone day boundaries, pass `--tz America/Los_Angeles` (uses
  the stdlib `zoneinfo`, so the IANA tzdata must be available on your
  system — on Linux that usually means the `tzdata` package).
- Summarization is one API call per bucket (day or week), with all
  conversations in that bucket concatenated into the prompt. Weekly
  buckets with heavy usage can exceed context — the tool truncates
  per-conversation text to `--max-chars-per-convo` (default 4000) as a
  blunt guard; there's no chunking/map-reduce summarization here, that's
  the main thing to add if you outgrow this.
- Model defaults to `claude-sonnet-5`; override with `--model` if you
  want a cheaper/faster one for this (e.g. Haiku 4.5).
