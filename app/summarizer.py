from __future__ import annotations

from anthropic import Anthropic

from app.parser import Conversation

SYSTEM_PROMPT = (
    "You summarize a batch of a user's Claude conversations from a single "
    "time period. For each conversation, note the topic and outcome in one "
    "line. Then give a short 'themes' section spotting anything recurring "
    "across conversations. Be concise and factual; do not invent details "
    "not present in the transcripts."
)


def _render_conversation(c: Conversation, max_chars: int) -> str:
    body = "\n".join(c.turns)
    if len(body) > max_chars:
        body = body[:max_chars] + "\n...[truncated]"
    return f"### {c.name} ({c.created_at.isoformat()})\n{body}"


def summarize_bucket(
    client: Anthropic,
    label: str,
    conversations: list[Conversation],
    model: str,
    max_chars_per_convo: int,
) -> str:
    transcripts = "\n\n".join(_render_conversation(c, max_chars_per_convo) for c in conversations)
    user_prompt = (
        f"Period: {label}\n"
        f"Number of conversations: {len(conversations)}\n\n"
        f"{transcripts}"
    )
    response = client.messages.create(
        model=model,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return "".join(block.text for block in response.content if block.type == "text")
