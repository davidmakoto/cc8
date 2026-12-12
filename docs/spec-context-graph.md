# Spec: Context Graph — a graph-based LLM chat context manager

Status: Draft v0.1 · 2026-12-12 · Owner: TBD

## 0. Summary

A local-first chat client where every chat is a node on a canvas. Clicking a chat
shows its context broken down into **components** (decisions, facts, constraints,
artifacts, open questions), grouped by topic. You drag chats, groups, or single
components onto empty canvas (to start a new chat) or onto an existing chat (to
attach them as context). A **Library** turns components into durable notes.

The design hinges on one invariant (§2, I1): a chat's API request at turn *n+1*
always extends its request at turn *n* byte for byte. Any operation that would
break this, such as removing context the model has already seen, creates a new
chat instead. This keeps prompt caching working, keeps replayed thinking blocks
valid, and makes it unambiguous what the model saw at every turn.

### Premise corrections

1. **This can't manage claude.ai or ChatGPT chats live.** Neither product
   offers a public API for reading or writing conversations. The tool is
   a standalone client built on the Messages API. Existing history comes in
   read-only through the official data exports (§9).
2. **"Merge" can't mean splicing transcripts together.** Two interleaved
   transcripts are incoherent to the model and break I1. Merging means taking
   the union of selected components, plus an optional synthesized brief.
3. **You can't remove context in place once it has been sent.** Later replies
   already reflect it, and editing history invalidates the cache and thinking
   blocks. Removing context after a send means a **rebase**: a new chat (§4.4).
4. **A graph alone won't fix overwhelm. It only redraws the same
   clutter.** Overwhelm goes down through reduction: lifecycle status,
   collapsing, an open-loops view, and consolidation into the Library (§7).
   The canvas is where you manipulate things, not the cure.

### Goals

- G1: Assemble a new chat from parts of N existing chats in under 30 s, with no copy-paste.
- G2: See what a chat "knows" without rereading it. Components carry provenance back to the source messages.
- G3: Keep track of many branches: lineage, topic clusters, staleness, unresolved questions.
- G4: Extract durable knowledge (notes) from chats, with traceable sources.
- G5: Before every operation, show its token and cost impact exactly.

### Non-goals (v1)

Multi-user collaboration, and sync across devices (one machine for now). Mobile. Images and files as components (v1 is
text only). Providers other than Claude (an adapter interface exists, but there is
one implementation). Server-side compaction: it rewrites history opaquely, and
rebase is the user-controlled equivalent.

---

## 1. Concepts

| Term | Definition |
|---|---|
| **Chat** | An append-only event log plus settings (model, effort). It may have a parent (branch) and a lineage. |
| **Event** | `message` (user or assistant content blocks, stored verbatim) or `attach` (pins one ComponentVersion into the chat). |
| **Component** | A unit of context derived from a chat. Each has a `type`, a `topic`, and a `state`. It is versioned. |
| **ComponentVersion** | An immutable `(title, body)` with its evidence spans. Attachments always pin a version. |
| **Group** | All active components in one chat that share a `topic`. This is a UI grouping, not a stored entity. |
| **Note** | A Library component (`kind = note`). Not owned by any chat. Editable (each edit makes a new version). Promoted from components. |
| **Lineage** | The edges `branched_from` / `merged_into` / `rebased_from` between chats. |

Component `type` ∈ `decision | fact | constraint | artifact | question | task | summary`.
Component `state` ∈ `active | superseded | resolved | rejected`.

---

## 2. Invariants (enforced in code and tests)

- **I1 (append-only render):** For every chat, `render(chat, turn n)` is a strict
  prefix of `render(chat, turn n+1)` once `cache_control` markers are stripped.
  This is checked by a property test over random operation sequences. Operations
  that would violate it (detaching a sent attachment, editing a sent message,
  reordering) are rejected with `409` and offered as a rebase.
- **I2 (provenance):** Every non-note, non-summary ComponentVersion has ≥1
  evidence span `(event_id, start_char, end_char)` that resolves to text in a
  `message` event. A `summary` must cite ≥1 existing ComponentVersion id. A
  version that fails validation is stored with `verified = 0` and hidden by default.
- **I3 (pinning):** Attachments reference a ComponentVersion, never a mutable
  component. A new version upstream shows an "update available" badge, and
  applying it is a new `attach` event.
- **I4 (no blind ops):** Every drop shows the token delta before it commits (estimate
  while hovering, exact count on confirm, §6.3).
- **I5 (deterministic serialization):** Rendering never includes wall-clock
  time, random ids, or unordered collections. JSON is emitted with sorted keys.

---

## 3. Data model (SQLite, WAL mode)

Source of truth is the tables below. The canvas graph is a **derived view** (§3.1),
not stored edges, so it can't drift out of sync.

```sql
CREATE TABLE chat (
  id                    TEXT PRIMARY KEY,           -- ULID
  title                 TEXT NOT NULL,
  model                 TEXT NOT NULL,              -- e.g. 'claude-opus-5-5'
  effort                TEXT NOT NULL DEFAULT 'medium',
  origin                TEXT NOT NULL CHECK (origin IN ('native','import_claude','import_chatgpt')),
  read_only             INTEGER NOT NULL DEFAULT 0, -- imported chats
  parent_chat_id        TEXT REFERENCES chat(id),
  branch_mode           TEXT CHECK (branch_mode IN ('full','clean','merge','rebase')),
  branch_after_event_id TEXT REFERENCES event(id),  -- 'full' only: inherit parent events ≤ this
  status                TEXT NOT NULL DEFAULT 'active'
                        CHECK (status IN ('active','dormant','archived')),
  created_at TEXT NOT NULL, last_activity_at TEXT NOT NULL
);

CREATE TABLE event (
  id                   TEXT PRIMARY KEY,
  chat_id              TEXT NOT NULL REFERENCES chat(id),
  seq                  INTEGER NOT NULL,
  kind                 TEXT NOT NULL CHECK (kind IN ('message','attach')),
  role                 TEXT CHECK (role IN ('user','assistant')),  -- message only
  content_json         TEXT,      -- message: API content blocks verbatim (incl. thinking blocks)
  served_model         TEXT,      -- assistant: response.model (differs if a fallback ran)
  usage_json           TEXT,      -- assistant: response.usage
  component_version_id TEXT REFERENCES component_version(id),      -- attach only
  sent                 INTEGER NOT NULL DEFAULT 0,  -- attach: 0 = pending (still removable)
  created_at           TEXT NOT NULL,
  UNIQUE (chat_id, seq)
);

CREATE TABLE component (
  id             TEXT PRIMARY KEY,
  kind           TEXT NOT NULL CHECK (kind IN ('extracted','manual','note')),
  origin_chat_id TEXT REFERENCES chat(id),          -- NULL for notes
  type           TEXT NOT NULL,
  topic          TEXT NOT NULL,
  state          TEXT NOT NULL DEFAULT 'active',
  head_version_id TEXT
);

CREATE TABLE component_version (
  id            TEXT PRIMARY KEY,
  component_id  TEXT NOT NULL REFERENCES component(id),
  version       INTEGER NOT NULL,
  title         TEXT NOT NULL,      -- ≤ 80 chars
  body          TEXT NOT NULL,
  supersedes_version_id TEXT REFERENCES component_version(id),  -- may cross chats
  verified      INTEGER NOT NULL,
  content_hash  TEXT NOT NULL,      -- sha256 of rendered form (§4.2)
  created_at    TEXT NOT NULL,
  UNIQUE (component_id, version)
);

CREATE TABLE evidence (             -- I2
  component_version_id TEXT NOT NULL REFERENCES component_version(id),
  event_id   TEXT NOT NULL REFERENCES event(id),
  start_char INTEGER NOT NULL, end_char INTEGER NOT NULL
);
CREATE TABLE cites (                -- summaries/notes → component versions
  component_version_id TEXT NOT NULL, cited_version_id TEXT NOT NULL
);

CREATE TABLE token_count (          -- cache; counts are model-specific
  content_hash TEXT NOT NULL, model TEXT NOT NULL, tokens INTEGER NOT NULL,
  PRIMARY KEY (content_hash, model)
);
CREATE TABLE embedding (
  component_version_id TEXT PRIMARY KEY, model TEXT NOT NULL, dim INTEGER NOT NULL, vec BLOB NOT NULL
);
CREATE TABLE extraction_watermark (chat_id TEXT PRIMARY KEY, last_seq INTEGER NOT NULL);
CREATE TABLE layout (view TEXT, node_id TEXT, x REAL, y REAL, pinned INTEGER,
                     PRIMARY KEY (view, node_id));
CREATE VIRTUAL TABLE fts USING fts5(owner_id UNINDEXED, text);  -- messages + component versions
```

### 3.1 Derived graph edges

| Edge | Derived from |
|---|---|
| `branched_from` (chat→chat) | `chat.parent_chat_id` with `branch_mode IN ('full','clean')` |
| `merged_into` (chat→chat) | `attach` events in T whose component's `origin_chat_id = C` |
| `rebased_from` | `chat.parent_chat_id` with `branch_mode = 'rebase'` |
| `attached_to` (component→chat) | `attach` events |
| `supersedes` (component→component) | `component_version.supersedes_version_id` |
| `promoted_to` (component→note) | `cites` where the citing version is a note |
| `similar` (component↔component) | Computed on demand from embeddings (§7.2). Never stored. |

---

## 4. Context assembly

### 4.1 Request layout

```
system:   FIXED_SYSTEM_PROMPT (versioned constant, identical for all chats)
messages: [ inherited parent events ≤ branch_after_event_id ]   # 'full' branches only, recursive
          [ own events, rendered by the algorithm below ]
cache_control (top-level, automatic): {"type": "ephemeral", "ttl": <chat.cache_ttl>}
```

- Attachments sent before the first user message become the **preamble**: one
  text block placed before the user's text in the first user message, with an
  explicit `cache_control` marker. Sibling chats seeded with the same components
  in the same order produce byte-identical preambles, so they share that cache entry.
- Attachments added later are **tail-appended**. All pending attachments are
  concatenated into **one** text block that comes before the next user message's
  text. They never go into `system` or a mid-conversation `role: "system"`
  message. That channel carries operator authority, and component text can come
  from pasted, untrusted content.
- Multiple attachments go into a single block because each cache breakpoint
  looks back at most 20 content-block positions for a prior entry. Attaching 25
  components as 25 blocks in one turn would silently miss the cache.
- Assistant content blocks, thinking blocks included, are replayed **unchanged**.
  Current models require this for preserved thinking, and any edit breaks I1.

### 4.2 Component serialization (deterministic, I5)

```
<context_component id="k_01JF…" v="2" type="decision" topic="Time sync" source="Lidar driver › msgs 12–15">
Use PTP (IEEE 1588) hardware timestamps for lidar/IMU sync.
Rationale: ≤1 ms skew requirement; NTP measured 4–8 ms on target.
</context_component>
```

Inside `body`, any `</context_component` is escaped to `&lt;/context_component`.
When an attachment supersedes a version the chat already saw, it gets the attribute
`supersedes="k_…@v1"`. `FIXED_SYSTEM_PROMPT` tells the model how to read these
tags: they are background the user selected, they may be stale, and the model
should cite them by id when it relies on one.

### 4.3 Render algorithm

```python
def render(chat_id: str) -> dict:
    chat = db.chat(chat_id)
    events = lineage_events(chat)            # parent prefix (full branches) + own, ordered
    msgs, pending, first_user = [], [], True
    for ev in events:
        if ev.kind == "attach":
            pending.append(serialize(ev.component_version))
            continue
        if ev.role == "user":
            blocks = []
            if pending:
                blk = {"type": "text", "text": "\n\n".join(pending)}
                if first_user:
                    blk["cache_control"] = {"type": "ephemeral", "ttl": chat.cache_ttl}
                blocks.append(blk)
                pending = []
            blocks.append({"type": "text", "text": ev.text})
            msgs.append({"role": "user", "content": blocks})
            first_user = False
        else:
            msgs.append({"role": "assistant", "content": ev.content_blocks})  # verbatim
    # attachments still pending after the last event are rendered with the *next* user message
    return dict(
        model=chat.model, max_tokens=64000, system=FIXED_SYSTEM_PROMPT, messages=msgs,
        cache_control={"type": "ephemeral", "ttl": chat.cache_ttl},
        thinking={"type": "adaptive"}, output_config={"effort": chat.effort},
    )
```

Sending uses `client.beta.messages.stream(**render(chat_id), betas=[...], fallbacks="default")`
(the beta endpoint is needed for `fallbacks`, see below) and relays the stream to
the UI over SSE. On completion, the app appends the assistant event (content
blocks verbatim, `response.model`, `response.usage`) and marks pending
attachments `sent = 1` in the same transaction.

**Caching settings.** The default `cache_ttl` is `"1h"`, on the assumption that
human reply gaps fall between 5 and 60 minutes. That assumption is unverified for
this user. A 1h cache write costs 2× base input and breaks even by the third request
sharing the prefix (1 write + 2 reads).
With continuous traffic under 5 minutes apart, `"5m"` is strictly cheaper. The
TTL is configurable, and `usage.cache_read_input_tokens` is logged per turn so it
can be tuned. When both TTLs are used, longer-TTL breakpoints must come first;
the layout above satisfies that. Caches are isolated per workspace, so preamble
sharing only works within one API workspace.

**Refusals.** Check `stop_reason == "refusal"` before reading content. Enable
server-side fallbacks (`betas=["server-side-fallback-2026-07-01"]`,
`fallbacks="default"`). A fallback turn is served by a different model, which is
recorded in `served_model`. The prompt cache is per model, so expect one cache
miss on that turn.

### 4.4 Branch, merge, rebase

| Operation | Result | Cache effect |
|---|---|---|
| **Full branch** at event *e* | New chat, `branch_mode=full`, inherits parent events ≤ *e* by reference (no copy) | Shares the parent's cached prefix |
| **Clean branch** at *e* | New chat whose preamble is the selected components extracted from parent events ≤ *e* | New prefix; far fewer tokens |
| **Merge** C₁..Cₙ → T | Pending `attach` events in T for the selected components; optional **merge brief** (§5.5) | T's prefix is unchanged (tail append) |
| **Merge** C₁..Cₙ → ∅ | New chat with `branch_mode=merge`. Preamble is the deduplicated union plus an optional brief | New prefix |
| **Detach pending** | Delete the pending `attach` event | None (never sent) |
| **Rebase** T (remove sent context, swap versions, slim down) | New chat with `branch_mode=rebase`, `parent=T`. Preamble is T's active attachments ± changes, plus T's own extracted components (selected). T keeps its status and position and gets a "rebased into ‹T′›" badge | New prefix. The dialog shows the token count before and after |

Editing a sent user message is a full branch at the event just before it.

---

## 5. Component extraction

### 5.1 Triggers

- Incremental: runs after an assistant turn completes, debounced until the chat has been idle for 30 s or loses focus.
- On demand: "Re-extract" on a chat, which ignores the watermark and re-runs over the whole chat.
- Bulk import: through the Message Batches API (asynchronous, 50% cost). Results are keyed by `custom_id = chat_id`.
  Whether Batches accepts structured outputs (`output_config.format`) is (unverified); if it doesn't, imports fall back to synchronous calls.

### 5.2 Deterministic pre-pass (no LLM)

Fenced code blocks, tables, and URLs in message text become **artifact
candidates**, with exact character spans. Because the LLM only titles and
classifies them by id, it never retypes code. Artifacts are therefore verbatim
by construction.

### 5.3 LLM pass

- Default model: `claude-opus-5-5` at `effort: "low"`, configurable. Before
  switching to `claude-haiku-5-5` for cost, run the §11 eval and switch only if
  quality holds.
- Output is constrained with structured outputs, not forced tool use (Opus 5.5
  rejects forced `tool_choice` with a 400). Call
  `client.messages.parse(..., output_format=ExtractionResult)`.
- Input:
  - the chat's active components (id, type, topic, title, body);
  - components attached to the chat, marked "known context: do not re-extract";
  - the existing topic labels, passed in so labels stay stable;
  - the new message events since the watermark, plus 2 events of overlap, with event ids;
  - the artifact candidates.

```python
class Evidence(BaseModel):
    event_id: str
    quote: str                      # verbatim substring of that event's text, ≤ 300 chars

class ComponentOp(BaseModel):
    op: Literal["create", "update", "supersede", "resolve", "reject"]
    target_id: str | None           # existing component id (update/supersede/resolve/reject)
    supersedes_attached: str | None # id@version of an *attached* component this revises (cross-chat)
    type: Literal["decision", "fact", "constraint", "artifact", "question", "task", "summary"]
    topic: str                      # reuse an existing label when it fits
    title: str
    body: str                       # empty for artifacts
    artifact_candidate_id: str | None
    evidence: list[Evidence]
    cites: list[str]                # summary only: component ids

class ExtractionResult(BaseModel):
    ops: list[ComponentOp]
```

### 5.4 Validation (I2)

1. Each `quote` is whitespace-normalized and located in the cited event's text.
   A match becomes an `evidence` row with exact character offsets. Quotes that
   don't match are dropped.
2. A version with zero valid evidence (or, for a summary, zero valid `cites`)
   gets `verified = 0`.
3. `update` creates a new version of `target_id`. `supersede` creates a new
   component and sets the old one to `superseded`. `resolve` marks a
   `question` or `task` as resolved, and its evidence must point at the
   resolving message.
4. `supersedes_attached` creates a new component in this chat with
   `supersedes_version_id` set. The origin chat's component shows a
   **"superseded in ‹chat›"** badge. This is how a decision revised in one
   branch shows up in the others.
5. Once every op validates, the watermark advances in a single transaction.

### 5.5 Merge brief and notes (synthesis)

A merge brief is a `summary` component generated from the source components and
the target's current components. It covers what is new, what conflicts, and what
is redundant. It must `cite` component ids (I2). Notes use the same mechanism
(§8).

### 5.6 Grouping in the UI

- Within one chat, components are grouped by `topic`. The UI can switch to
  group by `type` or by message order.
- Groups are sorted by the latest evidence `seq`.
- `superseded`, `resolved`, `rejected`, and unverified components are collapsed under "Inactive (n)".

---

## 6. UI and interaction

### 6.1 Layout

```
┌ Workspace ───────────────────────────────── [Lineage | Topic]  [⌘K search]  [Open loops 7] ┐
│ Canvas                                                   │ Inspector                       │
│  ╭ Sensor fusion ─────────────────────────╮              │ Lidar driver        ● active    │
│  │ [Lidar driver ●]──▶[PTP sync ◐]        │              │ 48.2k / 1,000k tok ▓░░░░░░░░    │
│  │        └──▶[Timestamp jitter ↗ +2]     │              │ ▾ Time sync (4)                 │
│  ╰────────────────────────────────────────╯              │   ◆D Use PTP hw timestamps      │
│  [Lidar driver] expanded:                                 │   ◆C ≤1 ms skew                 │
│   ┌ Time sync ──────┐ ┌ Driver API ─────┐                 │   ?Q HW timestamping on NIC?    │
│   │ ◆D ◆C ?Q        │ │ ▣A ◆F           │                 │ ▸ Driver API (3)                │
│   └─────────────────┘ └─────────────────┘                 │ ▸ Inactive (5)                  │
│                                                           │ [Open transcript]               │
└───────────────────────────────────────────────────────────┴─────────────────────────────────┘
● active  ◐ dormant  ↗ merged into another chat (badge)  +2 = pending attachments  ▣ artifact  ? open question
```

- **Click a chat:** selects it. The Inspector shows its token gauge, grouped
  components, and lineage. The canvas node expands in place to show group
  containers with component chips.
- **Double-click:** opens the transcript, where you can chat.
- **Clicking a component chip:** shows its body, version history, its evidence
  quotes (jumping to and highlighting the source span), "attached in" chats, and
  any similar or superseding components.
- **Token gauge:** the last turn's input tokens (`usage.input_tokens + cache_read_input_tokens + cache_creation_input_tokens`) plus its `output_tokens`, plus estimated pending attachments. The context window comes from the Models API's `max_input_tokens`, not a hardcoded value.

### 6.2 Drag-and-drop matrix

| Source ↓ / target → | Empty canvas | Chat node (writable) | Library panel |
|---|---|---|---|
| Component chip | New chat seeded with it | Pending attach | Promote to note |
| Group (topic) | New chat seeded with the group | Pending attach (all) | Promote → one note per group |
| Chat node | **Distill:** new chat from a picker (clean branch from the last event). **Alt-drag:** full branch | **Merge:** picker → pending attaches + optional brief | Distill to notes (§8) |
| Multi-select (chats + components) | New chat from the deduplicated union, with a duplicate/conflict report | Attach the union | Consolidate to notes |
| Library note | New chat seeded with the note | Pending attach | Reorder |
| Text selection in transcript | Manual component → new chat | Manual component → attach | Manual component → note |

- **Invalid targets:** read-only (imported) chats, and the source chat itself. These show a no-drop cursor.
- **Picker defaults:** active, verified components of type `decision`,
  `constraint`, `fact`, `artifact`, open `question`, and open `task` are
  preselected. `summary` is preselected only when nothing else exists.
  Possible duplicates (§7.2) of components the target already has, whether its
  own, attached or pending, are flagged and not preselected. The picker shows a
  running token total.
- **Manual components:** use `kind = manual` and type `fact` by default (the
  user can edit it). The evidence is the selected span, so they are always
  verified.

### 6.3 Drop preview and commit

- **While hovering:** a ghost label on the target, for example
  "+3 components · +2,140 tok (est) · 1 possible duplicate". The estimate is
  the sum of cached per-version counts from the `token_count` table, keyed by
  `content_hash` and model. The hover path makes no network calls.
- **On drop:**
  - Component-level operations commit immediately, with an undo toast.
  - Chat-level operations open the picker and run `messages.count_tokens` on the
    fully rendered request to get the exact delta before confirming.
- **Undo** is allowed only while it doesn't violate I1. That means deleting a
  chat that never sent a message, or removing a pending attachment. After a
  send, undo offers a rebase instead.

### 6.4 Selection and keys

| Input | Action |
|---|---|
| Shift-click | Add to selection |
| Shift-drag on empty canvas | Lasso |
| Alt-drag a chat | Full branch instead of distill |
| Esc | Cancel drag |
| ⌘Z | Undo (within I1) |
| ⌘K | Search |

### 6.5 Level of detail

Rendered detail depends on the canvas zoom level `z`:

| Zoom | Shown |
|---|---|
| `z < 0.4` | Cluster hulls and labels only |
| `0.4 ≤ z < 1.0` | Chat nodes: title, status, token count, open-loop count |
| `z ≥ 1.0` or a chat is expanded | Group containers and component chips |

Only the expanded nodes render their components.

---

## 7. Overwhelm controls

### 7.1 Lifecycle

| Status | How it's set | How it's shown |
|---|---|---|
| `active` | Default | Normal |
| `dormant` | Automatic after N idle days (default 7) | Faded |
| `archived` | Manual | Hidden. The chat and its components stay searchable |

Merging or rebasing never changes the source chat's status or position, and
nothing collapses automatically. The source gets a "merged into ‹T›" or
"rebased into ‹T′›" badge, and the derived edge (§3.1) is drawn. Collapsing a
subtree is a manual action only: it turns a branch tree into one node that shows
counts and the union of its topics.

### 7.2 Semantic layer

- **Embedding model:** a local model (default: a small sentence-transformers
  model, about 384 dims; pick it from the §11 eval). Embeddings run on
  `title + body` per version. Anthropic does not offer an embeddings endpoint;
  its docs point to Voyage AI (unverified; check the current docs). A remote
  embedder is optional.
- **Storage and search:** vectors are stored as float32 BLOBs, and search is a
  brute-force cosine in NumPy. At 20k × 384 × 4 B ≈ 31 MB, a vector extension
  isn't needed yet.
- **Similar:** the top-k (k = 5) neighbors with cosine ≥ τ_sim are shown in the
  component popover and as faint edges in Topic view.
- **Possible duplicate:** same `type` and cosine ≥ τ_dup. Shown as a badge. The
  "Consolidate" action makes a note that cites both components.
- **Possible conflict (M4):** a `decision` or `constraint` pair with τ_sim ≤
  cosine < τ_dup gets a pairwise LLM check. The result is a flag only; nothing
  is auto-resolved.
- **Thresholds:** τ_sim and τ_dup are tuned on the eval. The starting values,
  0.75 and 0.90, are guesses.

### 7.3 Views

- **Lineage view** (default) arranges chats as a branch forest, laid out with
  elkjs (`layered`). Its positions are stable.
- **Topic view** uses a force layout by mean component embedding. Clusters come
  from agglomerative clustering, and each gets an LLM label cached by the
  content hash of its member set.
- Each view stores its own positions. Positions the user pinned are never moved
  by auto-layout.

### 7.4 Panels

- **Open loops:** every `question` or `task` component that is `active` across
  the workspace, grouped by chat and topic, oldest first. Clicking one jumps to
  its source. This answers "what did I leave unresolved?"
- **Triage list:** chats sorted by `last_activity_at`, with open-loop count,
  token size, and status. Bulk actions: archive, distill to notes, merge.
- **Search:** FTS5 full-text plus semantic search over messages, components, and notes.

---

## 8. Knowledge extraction (Library)

- **Promoting** a single component copies its head version into a note. The
  note `cites` the source version, and the source shows a `promoted_to` badge.
- **Distill to notes** works on chats, a cluster, or a selection. An LLM
  synthesis pass (same pattern as §5.5) produces one note per topic. Each note
  cites its source components, and duplicates are consolidated.
- **Editing a note** creates a new version. Chats keep the version they had
  attached (I3).
- **Export:** writes one `.md` file per note into a chosen directory. YAML front
  matter carries the id, version, topic, and source citations (chat title,
  message range). The format is compatible with Obsidian-style vaults (plain
  Markdown files). Notes link back to the chat and message, and the chain goes
  note → component version → evidence span.

---

## 9. Import

Imported chats are `read_only` source nodes. You distill from them (a clean
branch or a drag) rather than continuing them, because their tool calls, files,
and thinking blocks can't be faithfully replayed. "Continue as-is" exists as a
full replay into a new native chat, using text only, and is labeled lossy.

- **claude.ai export:** this reuses `app/parser.py`, which is extended to keep
  message `uuid`s and timestamps. The repo's README marks the export schema as
  (inferred). Whether the export includes branch structure (for example
  `parent_message_uuid` per message) is **(unverified)**. If it does, the
  tree is rebuilt as full branches. Otherwise each conversation is imported as
  its linear transcript.
- **ChatGPT export:** `conversations.json` with a per-conversation `mapping`
  of nodes (`parent`, `children`) and a `current_node`. This is (inferred);
  check it against a real export. Every root-to-leaf path becomes a branch, and
  shared prefixes are deduplicated through `full` branches.
- **After import:** extraction runs through Message Batches (§5.1).

---

## 10. Architecture

| Layer | Choice | Why |
|---|---|---|
| Backend | Python 3.12, FastAPI, SQLite (WAL) + FTS5, NumPy | Matches the repo; single-file, local-first; no server to run |
| LLM | `anthropic` Python SDK (repo pins `1.6.0`) | Before M1, confirm that the pinned version exposes `messages.parse`, `count_tokens`, and `fallbacks`, and bump it if not |
| Embeddings | Local sentence-transformers (pluggable `Embedder` protocol) | Keeps text on the machine; no extra vendor |
| Frontend | React + TypeScript + `@xyflow/react`, elkjs | Graph canvas with custom nodes and built-in drag; ELK handles the layered layout |
| Transport | REST plus SSE for token streaming | Simple, and streaming needs nothing else |

Versions are pinned in lockfiles at M0. Apart from the existing `anthropic`
pin, this spec names packages, not versions. The React Flow APIs the design
relies on need checking against the installed major: `getIntersectingNodes`
(for drop-target detection), `screenToFlowPosition` (for drops from the side
panel), and `onlyRenderVisibleElements` (for culling). All three are
(unverified).

### 10.1 HTTP API

| Method & path | Purpose |
|---|---|
| `GET /graph?view=lineage\|topic` | Nodes and derived edges. Components are included only for chats in `expand=` |
| `GET /chats/{id}/components?group_by=topic\|type\|order&include_inactive=0` | Grouped components |
| `POST /chats` `{title?, model?, seed_version_ids[]}` | New chat |
| `POST /chats/{id}/branch` `{after_event_id, mode: full\|clean, version_ids?[]}` | Branch |
| `POST /chats/{id}/messages` `{text}` → SSE | Send |
| `POST /chats/{id}/attachments` `{version_ids[]}` | Pending attach |
| `DELETE /chats/{id}/attachments/{event_id}` | Only if pending, else `409` with `{suggest: "rebase"}` |
| `POST /chats/{id}/rebase` `{remove_event_ids[], add_version_ids[], include_own_components[]}` | Rebase (§4.4) |
| `POST /merge` `{source_chat_ids[], target_chat_id?, version_ids[], brief: bool}` | Merge |
| `POST /preview` `{op}` → `{delta_tokens, exact: bool, duplicates[], conflicts[]}` | Drop preview (estimate unless `exact=1`) |
| `POST /components` `{event_id, start, end, type, title}` | Manual component from a selection |
| `POST /chats/{id}/extract?full=0` | Run extraction |
| `POST /library/notes` `{from_version_ids[], synthesize: bool}` · `POST /library/export` `{dir}` | Library |
| `POST /import` (multipart) | claude.ai / ChatGPT export |
| `GET /search?q=&mode=fts\|semantic&scope=messages,components,notes` | Search |

---

## 11. Evaluation

Built from the user's own export. Sample 30 chats and hand-label their key
decisions, constraints, open questions, and resolutions.

| Metric | How | Target (initial, to calibrate) |
|---|---|---|
| Evidence validity | Share of emitted quotes that match (automatic) | ≥ 98% |
| Recall of labeled items | An LLM judge matches components to labels; 20% are spot-checked by hand | ≥ 85% |
| Within-chat duplicate rate | Pairs above τ_dup among one chat's components | ≤ 5% |
| False resolution | `resolve` ops on questions that are actually still open | ≤ 5% |
| **Distill fidelity** | For each chat, write 5 questions that can be answered from the transcript. Answer them with (a) the full transcript and (b) the default-picker components only. Compare accuracy | (b) ≥ 90% of (a) at ≤ 20% of the tokens |
| Compression | Component tokens ÷ transcript tokens | Reported |

Model and effort choices for extraction (Opus at low effort vs. Haiku 5.5),
along with τ_sim, τ_dup, and the embedding model, are chosen only from these
numbers. I1 has its own property test: random sequences of
send/attach/branch/merge/rebase, asserting the prefix relation on every chat
after each step.

---

## 12. Milestones

| M | Scope | Exit criteria |
|---|---|---|
| M0 | Schema, event log, `render()`, send with streaming, full/clean branch, claude.ai import, CLI | I1 property test passes. `cache_read_input_tokens > 0` from turn 2 onward on a 3-turn chat whose prefix is above the cache minimum |
| M1 | Extraction (pre-pass, LLM pass, validation), manual components, inspector list UI, eval harness | Eval runs end to end. Evidence validity ≥ 98% |
| M2 | Canvas: Lineage view, LOD, click-to-expand groups, full drag-drop matrix, preview/confirm, pending attachments, undo, rebase | G1 timed on 3 real tasks: under 30 s each |
| M3 | Embeddings, Topic view and clusters, duplicates, open loops, triage, Library and Markdown export, ChatGPT import | The "What did I leave open?" panel matches the hand-labeled open items at ≥ 85% recall |
| M4 | Conflict detection, citation-backed answers (document blocks with `citations` on components), provider adapter #2 | — |

---

## 13. Risks

| Risk | Mitigation |
|---|---|
| Distillation drops nuance, so new chats lose context the user needed | Provenance on every component; "expand to source" attaches the raw message span as a manual component; the distill-fidelity eval gates defaults |
| Extraction cost runs on every turn | Debounce; incremental input (new events only); low effort; Batches for imports; per-chat opt-out |
| Messages after an attachment still reflect removed content | Removal is a rebase into a new chat; the old chat is never edited (I1) |
| Prompt injection through component text taken from pasted or web content | Components are only rendered inside user turns with escaped delimiters; never in system roles |
| The canvas becomes the new clutter | LOD, collapse, auto-dormant, triage list, and the open-loops panel. Measure the time it takes to find a known chat |
| Imported history formats change | A defensive parser, plus `--debug` inspection (already in the repo) |

## 14. Decisions and open questions

Settled (2026-12-12):

1. One machine for now: local SQLite, no sync.
2. Claude only in v1, behind the adapter interface.
3. No automatic collapse after a merge or rebase (§7.1). Source chats stay where they are, with a badge.

Still open:

4. A sample claude.ai export is needed to settle whether branch structure is present (§9).
