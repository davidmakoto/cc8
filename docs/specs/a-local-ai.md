# A. Local AI stack

## A1. Grammar-constrained decoding (size S, build-ready)

**Goal:** every local-model call that feeds code returns schema-valid JSON or an explicit error.

**Design**
- Run `llama-server`; send the schema per request with `response_format`. Do not hand-write GBNF unless the output is not JSON.
- One Pydantic model per task is the single source: it generates the schema, the prompt description and the validator.
- Pipeline: request → check finish reason → parse → Pydantic → semantic checks → accept, or one retry, or error. Never repair JSON with regex.

**Behaviour to design around** ([grammars/README](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md))
- The schema only constrains sampling. The model never sees it, so describe the fields in the prompt.
- Unsupported schema features are **skipped silently**. Numeric `minimum`/`maximum` work for `integer`, not `number`. `uniqueItems`, `not` and `if/then/else` are unsupported. Enforce these in Pydantic.
- `additionalProperties` defaults to false.
- Write bounded repeats as `x{0,N}`; long runs of `x?` can be extremely slow.

```python
# pip install "pydantic>=2,<3" "requests>=2,<3"
import requests
from typing import Literal
from pydantic import BaseModel, Field

class Cmd(BaseModel):
    intent: Literal["printer_status", "set_timer", "log_note", "none"]
    minutes: int = Field(ge=0, le=600)   # 0 unless set_timer
    note: str = Field(max_length=200)    # "" unless log_note

def ask(text: str, url="http://127.0.0.1:8080") -> Cmd:
    r = requests.post(f"{url}/v1/chat/completions", timeout=60, json={
        "messages": [
            {"role": "system", "content":
             "Return JSON: intent (printer_status|set_timer|log_note|none), "
             "minutes (int, 0 unless set_timer), note (string, empty unless log_note). "
             "Use none when unsure."},
            {"role": "user", "content": text}],
        "temperature": 0, "max_tokens": 256,
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "cmd", "schema": Cmd.model_json_schema()}}})
    r.raise_for_status()
    c = r.json()["choices"][0]
    if c["finish_reason"] != "stop":     # "length" = truncated, invalid JSON
        raise RuntimeError(f"incomplete output: {c['finish_reason']}")
    cmd = Cmd.model_validate_json(c["message"]["content"])
    if (cmd.intent == "set_timer") != (cmd.minutes > 0):
        raise ValueError("intent and minutes disagree")
    return cmd
```
Checked against a stub HTTP server only (valid, truncated and contradictory replies). Running it on a real `llama-server` is milestone 1.

**Test:** 100 labelled inputs, including 20 that should return `none`. Run with and without the constraint.

**Acceptance [proposed]**
- 100/100 constrained outputs parse, or fail with a non-`stop` finish reason.
- Field accuracy is no worse than unconstrained. Constraint can hide confusion behind well-formed output, so report accuracy separately from validity.
- Median added latency under 10%.

**Risk:** reasoning models emit thinking tokens before the JSON. Test how the grammar interacts with your model's chat template before choosing it.

---

## A2. Local voice loop (size M)

**Goal:** hands-free query and logging at the printer or bench. Audio stays on Rodney.

**Pipeline:** push-to-talk → `whisper-server` (`/inference`, WAV in) → A1 `Cmd` → whitelisted handler → Piper → speaker.

**Decisions**
- **Push-to-talk first** (USB foot pedal or button). A wake word adds false triggers near fans and steppers. Add it only if the pedal annoys you.
- **Voice activity detection:** `whisper-server` has it built in (`--vad`, `--vad-model`). Use it to trim silence.
- **Piper package:** `piper-tts` 1.9.2, from `OHF-Voice/piper1-gpl`. It is GPL-3.0 and is currently looking for maintainers. Voices carry their own licences.
- **Safety:** read-only and logging intents run directly. Anything that heats, moves or cancels a print needs a physical button press.

**Milestones:** (1) WAV file to spoken answer, offline. (2) Live microphone. (3) Printer status handler. (4) Ten bench phrases during a print.

**Acceptance [proposed]:** over 50 utterances recorded beside a running printer, at least 90% correct intent, zero wrong actions, and a median under 2 s from key release to first audio.

**Risk:** noise dominates. Record the 50 clips first and use them to choose the microphone and whisper model.

---

## A3. Vault retrieval (size M)

**Goal:** ask the Obsidian vault a question and get passages with note links.

**Design**
- **Index:** SQLite with two tables over the same chunks: FTS5 for keywords and `sqlite-vec` 0.1.9 for embeddings. Merge the rankings with reciprocal rank fusion. `sqlite-vec` is pre-v1 and warns of breaking changes, so pin it and treat the index as disposable.
- **Why not a vector server:** exact search over one person's notes is fast enough (inferred). Revisit above about 10⁶ chunks.
- **Embeddings:** a second `llama-server --embedding` instance with a dedicated embedding model. That flag restricts the instance to embeddings.
- **Chunks:** split on headings, up to about 400 tokens, and prefix each with note title and heading path. Store path, heading, mtime and content hash.
- **Update:** re-embed only changed hashes; delete chunks of removed notes. The vault is opened read-only.
- **Answers:** retrieval alone ships first. Generated answers come second, using A1 to require a chunk ID for every claim and rejecting IDs that were not retrieved.

**Evaluate before tuning:** write 40 questions with the note that answers each, plus 10 with no answer in the vault.

**Acceptance [proposed]:** recall@5 of at least 0.85, and hybrid beats keyword-only. If it does not, drop the embeddings and keep FTS5.

---

## A4. GPU telemetry and shroud validation (size M, build-ready)

**Goal:** decide with numbers whether a printed shroud cools better than the alternative.

**Stack:** `nvidia_gpu_exporter` (port 9835) → Prometheus → Grafana, plus an inlet-air temperature sensor and a fan tachometer on a microcontroller. E1's node can host both.

**Fan data caveat:** the exporter omits per-fan metrics on [passively cooled GPUs](https://github.com/utkuozdemir/nvidia_gpu_exporter/blob/main/docs/METRICS.md). A shroud usually means exactly that kind of card, so read the shroud fan's tach wire directly.

```yaml
# prometheus.yml
global: {scrape_interval: 5s}
scrape_configs:
  - job_name: gpu
    static_configs: [{targets: ["localhost:9835"]}]
  - job_name: air            # ESPHome node from E1
    static_configs: [{targets: ["air-node.local:80"]}]
```

**Metric of merit:** thermal resistance, which removes most of the effect of room temperature and load:

`R = (T_gpu − T_inlet) / P`  [K/W]

- `T_gpu`: `nvidia_smi_temperature_gpu`
- `P`: `nvidia_smi_power_draw_watts`
- Throttling (NVML backend): `nvidia_smi_perf_policy_violation_seconds_total{policy="thermal"}`

**Experiment**
1. Fix the power limit and fan duty. Run a constant load until `T_gpu` changes less than 1 °C in 5 min.
2. Average the last 5 min. That is one run.
3. Compare shroud A, shroud B and the baseline. Do 3 runs each in shuffled order, reseating the shroud every time.
4. Measure noise in dB(A) at 1 m, or match noise and compare R.

**Acceptance:** report R with its spread per configuration. Call a winner only if the gap exceeds the run-to-run spread.

**Safety**
- PLA softens at about 60 °C and PETG at about 80 °C (typical glass transitions; check your filament). Log shroud wall temperature and use ASA or ABS if it comes near.
- Alert on stalled fan (0 RPM), on GPU temperature within 5 °C of `nvidia_smi_temperature_threshold_slowdown_celsius`, and on a missing exporter.
- Bind Prometheus and the exporter to localhost or the LAN only.
