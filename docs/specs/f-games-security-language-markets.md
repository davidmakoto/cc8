# F. Games, security, language, markets

## F1. Warcraft III map (size M)

**Goal:** one finished small map that other people play, not a large unfinished one.

**Decision:** Lua. It is a proper language with tables and closures, selectable in the World Editor's map options since patch 1.31. Tradeoff: Lua maps have reported multiplayer desyncs linked to garbage collection, so make the first map **single-player**.

**Scope:** 10 to 15 minutes, one mechanic, one hero, three waves or puzzles, no custom art.

**Code layout:** keep rules in plain Lua modules with no game calls, so they run under a desktop Lua interpreter with unit tests. A thin adapter calls the game API. Check the game's Lua version before choosing the desktop one.

**If going multiplayer:** never create objects or change game state inside a `GetLocalPlayer()` branch, keep long-lived references to timers and handles, and test with two real clients from the first week.

**Acceptance:** three people finish it without help; write down where each got stuck, change one thing, and retest.

---

## F2. CTF practice and hardening Rodney (size M)

**Goal:** each skill learned in a wargame becomes one checked control on Rodney.

**Scope rule:** only attack OverTheWire hosts, machines you own, or targets with written permission. Nothing gets tested against cor3.gg itself.

| Track | Wargame | Control on Rodney |
|---|---|---|
| Linux basics | Bandit (SSH, port 2220) | SSH keys only, no root login, audit sudoers and SUID files |
| Privilege escalation | Leviathan, then Narnia | patching, services under their own users, systemd sandboxing |
| Web | Natas | no model or dashboard UI exposed; reverse proxy with login |
| Crypto | Krypton | disk encryption, secrets out of shell history and git |

**Rodney baseline:** `ss -tulpn` shows nothing unexpected on a non-loopback address; firewall denies inbound by default; remote access through a VPN; backups restored once as a test. `llama-server`, Prometheus and Grafana deserve particular care, since they are easy to expose by accident.

**Notes:** keep a private log of technique, not passwords. OverTheWire asks players not to publish credentials.

**Acceptance:** Bandit complete; a port scan from another LAN machine matches a written allowlist; a script re-checks the baseline weekly and reports differences.

---

## F3. Boids and steering (size M)

**Goal:** one steering core used by both fish schools and lure drones.

**Core:** each behaviour returns a desired acceleration [m/s²]. A combiner applies them in priority order (avoid, then flee, then flock, then wander) until the acceleration budget is spent. Plain weighted sums let opposing forces cancel, and a fish then swims into a wall.

- **Fish:** separation, alignment, cohesion, flee predator, attraction to lure, avoid obstacles.
- **Lure drone:** seek, arrive, path follow, and evade, with a tighter turn limit.
- **Neighbours:** spatial hash with cell size equal to the perception radius. Limit vision to a forward cone.
- **Timestep:** fixed 60 Hz, separate from rendering. Seeded random numbers, so runs replay exactly.

**Tuning:** expose weights as data. Log polarisation (alignment, 0 to 1), nearest-neighbour distance [m] and collisions, so tuning uses numbers as well as eyes.

**Acceptance [proposed]:** 1,000 agents under 4 ms per step on your target machine; no wall penetration in a 10 min soak; the same seed gives the same result; a school visibly splits around a predator and rejoins.

**Play test:** realistic is not the same as fun. The player should be able to predict what a lure will do.

---

## F4. Sentence mining (size S)

**Goal:** a steady flow of cards from shows you already watch, in Spanish and Japanese.

**Tools:** asbplayer (subtitles, audio and screenshot) → AnkiConnect → Anki. Yomitan for lookups while reading. For scripts, use AnkiConnect's new API v1 (JSON-RPC 2.0); existing tools can stay on the older version 6 API.

**Card:** front is the sentence with one unknown word, plus audio. Back is that word's meaning, a screenshot and the source with timestamp. Japanese adds reading and pitch accent.

**Rules**
- One unknown per sentence. Skip the rest; there will be better ones.
- At most 10 new cards per day per language **[proposed]**. Reviews, not mining, are the real cost.
- Mark lines while watching and make cards afterwards. Do not pause every line.
- Separate decks, FSRS scheduling on, suspend leeches without guilt.
- Tag cards by source. Keep media clips private.

**Script:** a weekly check for duplicate target words, missing audio, and sentences with more than one unknown according to your known-word list.

**Acceptance after 30 days:** mining takes no more than 25% of watching time; mature retention within 5 points of your FSRS target; you still enjoy the show. If not, halve the card limit.

---

## F5. Options pricing (size M)

**Goal:** understand pricing and hedging error by building it. Research only: no broker connection. Not financial advice.

**Correct instrument:** Black-Scholes assumes European exercise. SPX and SPXW options are European and cash-settled. SPY options are American and pay dividends, so they need a binomial tree or similar.

**Stages**
1. **Black-Scholes-Merton** with dividend yield `q`: price, Greeks, implied volatility by a bracketed root-finder (Newton fails where vega is near zero).
2. **Binomial tree** for American exercise. It must converge to stage 1 for European options.
3. **Hedging simulation** on synthetic paths: sell a call, delta-hedge daily, study the P&L.
4. **Historical data**, last. Full option chains are mostly paid; settle the source and licence before writing a backtester.

**Reference values** (S = K = 100, T = 1 yr, r = 5%, σ = 20%, q = 0):

| Call | Put | Delta (call) | Gamma | Vega (per 1.00 σ) | Theta (call, per yr) |
|---|---|---|---|---|---|
| 10.4506 | 5.5735 | 0.6368 | 0.01876 | 37.524 | −6.414 |

**Tests:** the table to 4 significant figures; put-call parity to 1e-10; Greeks against central differences; implied volatility round trip; tree convergence.

**Backtest traps:** fill at bid or ask, never mid; use only quotes known at the time; include assignment, fees and expired strikes; AM-settled SPX uses an opening settlement value, not the previous close. A volatility index is not the implied volatility of your strike.

**Acceptance:** all tests pass; the hedging simulation shows error shrinking roughly with the square root of hedge frequency when realised volatility equals implied; and a written explanation of what happens when they differ.
