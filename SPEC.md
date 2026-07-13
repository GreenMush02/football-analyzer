# SPEC.md — Team Shape Analyzer

> Spec-driven development document. Work through phases **in order**. Do not start a phase until the previous phase's acceptance criteria pass. After completing each phase, stop and summarize what was built before continuing.

---

## 1. Project overview

**Team Shape Analyzer** is a football tactical-analysis platform. It ingests open event data (StatsBomb Open Data), computes tactical metrics (formation shape, PPDA, passing networks, defensive activity, field tilt), exposes them via a REST API, visualizes them on a pitch, and layers AI on top:

1. **Auto-generated tactical reports** (LLM turns metrics into analyst-style prose).
2. **Agentic match analyst** — a chat interface where an LLM agent answers natural-language tactical questions by calling internal metric tools (Anthropic tool use).

**Target audience of the demo:** football club data/analytics staff. The output must look like something a club analyst would actually use, not a toy.

### Non-goals (v1)
- No live/streaming data, no video processing, no computer vision.
- No user accounts / auth (single-user local demo).
- No player market-value or transfer data.
- No custom ML model training (a custom xG model is a documented "Phase 8 — optional", not part of v1).

---

## 2. Architecture

```
┌────────────────────┐     ┌──────────────────┐     ┌───────────────────┐
│ Python pipeline    │ --> │ PostgreSQL       │ <-- │ Spring Boot API   │
│ (ingest + metrics) │     │ (events+metrics) │     │ (REST + AI layer) │
└────────────────────┘     └──────────────────┘     └───────┬───────────┘
                                                            │
                                              ┌─────────────┴───────────┐
                                              │ React frontend          │
                                              │ (pitch viz + AI chat)   │
                                              └─────────────────────────┘
```

**Division of responsibility (strict):**
- **Python** (`/pipeline`): downloads StatsBomb open data, parses events, computes ALL tactical metrics, writes both raw events and precomputed metric results to PostgreSQL. Also generates static matplotlib/mplsoccer PNGs as a fallback artifact.
- **Spring Boot** (`/api`): read-only over metric tables + owns the AI layer (report generation and the agentic analyst via Anthropic Messages API with tool use). Never computes tactical metrics itself — it reads precomputed values. Java 21, Spring Boot 3.x, Maven.
- **React** (`/web`): Vite + React + TypeScript. Renders pitch visualizations from API JSON (SVG pitch, not images), report view, and the agent chat.

**Rationale:** clean separation shows both data-engineering and backend-engineering skill; the API stays fast because metrics are precomputed.

---

## 3. Repository structure

```
team-shape-analyzer/
├── SPEC.md                  # this file
├── README.md                # setup + screenshots + architecture diagram
├── docker-compose.yml       # postgres (+ optionally api/web later)
├── .env.example
├── pipeline/                # Python 3.11+
│   ├── pyproject.toml       # deps: statsbombpy, pandas, sqlalchemy, psycopg2-binary, mplsoccer, matplotlib
│   ├── src/pipeline/
│   │   ├── ingest.py        # download + load competitions/matches/events
│   │   ├── db.py            # engine, session, schema DDL helpers
│   │   ├── models.py        # SQLAlchemy models
│   │   ├── metrics/
│   │   │   ├── formation.py
│   │   │   ├── ppda.py
│   │   │   ├── passing_network.py
│   │   │   ├── defensive_activity.py
│   │   │   └── field_tilt.py
│   │   ├── viz/pitch_plots.py   # mplsoccer PNG exports (fallback artifacts)
│   │   └── cli.py           # `python -m pipeline.cli ingest|compute|plot`
│   └── tests/
├── api/                     # Spring Boot 3.x, Java 21, Maven
│   └── src/main/java/com/tsa/
│       ├── match/           # controllers + services for metric endpoints
│       ├── ai/              # AnthropicClient, ReportService, AgentService, tools/
│       └── config/
└── web/                     # Vite + React + TS
    └── src/
        ├── components/pitch/    # SVG Pitch, FormationOverlay, PassingNetworkOverlay, Heatmap
        ├── pages/               # MatchList, MatchDashboard, CompareTeams, AgentChat
        └── api/client.ts
```

---

## 4. Data source

- **StatsBomb Open Data**: use the `statsbombpy` package (no credentials needed for open data).
- Default demo dataset: **UEFA Euro 2024** and **FIFA World Cup 2022** (both have wide coverage; many matches include 360 freeze-frame data).
- Pitch coordinate system: StatsBomb pitch is **120 x 80**, origin top-left, attacking left→right for the team in possession. Persist coordinates as-is; normalize direction of play only at metric-computation time (document the convention in code comments).
- Respect and note the StatsBomb open data license in README (attribution required).

---

## 5. Database schema (PostgreSQL 16)

Raw layer:

```sql
teams(team_id PK, name)
players(player_id PK, name, team_id FK)
competitions(competition_id, season_id, name, season_name, PK(competition_id, season_id))
matches(match_id PK, competition_id, season_id, match_date, home_team_id FK,
        away_team_id FK, home_score, away_score, stadium, has_360 boolean)
events(event_id UUID PK, match_id FK, team_id FK, player_id FK NULL,
       period smallint, minute smallint, second smallint,
       type text,                -- Pass, Shot, Pressure, Duel, Interception, ...
       x real NULL, y real NULL, -- location
       end_x real NULL, end_y real NULL,
       outcome text NULL,
       pass_recipient_id bigint NULL,
       under_pressure boolean DEFAULT false,
       raw jsonb)                -- full original event for anything not modeled
CREATE INDEX ON events(match_id, team_id, type);
```

Precomputed metric layer (written by pipeline, read by API):

```sql
metric_formation(match_id, team_id, phase text,        -- 'in_possession' | 'out_of_possession' | 'all'
                 period smallint NULL,                 -- NULL = full match
                 positions jsonb,                      -- [{player_id, name, jersey, avg_x, avg_y, touches}]
                 PK(match_id, team_id, phase, period))
metric_ppda(match_id, team_id, period smallint NULL, ppda real,
            opp_passes int, def_actions int, PK-like unique index)
metric_passing_network(match_id, team_id,
                       nodes jsonb,   -- [{player_id, name, avg_x, avg_y, pass_count}]
                       edges jsonb)   -- [{from_id, to_id, count}] only count >= 3
metric_defensive_activity(match_id, team_id, grid jsonb)  -- 12x8 bin counts of defensive actions
metric_field_tilt(match_id, team_id, period smallint NULL, tilt_pct real)
match_report(match_id, team_id NULL, report_md text, model text, created_at timestamptz)
```

---

## 6. Metric definitions (authoritative — implement exactly)

1. **Formation / average positions**: for a given phase, average (x, y) of each starting player's on-ball events (in possession) or defensive+pressure events (out of possession). Normalize so the analyzed team always attacks left→right. Exclude players with < 5 qualifying events. Include per-period variant.
2. **PPDA** = (opponent passes attempted in the opponent's own defensive 60% of the pitch, i.e. x < 72 from the opponent's attacking perspective) ÷ (analyzed team's defensive actions in that same zone). Defensive actions = tackles (Duel type "Tackle"), interceptions, fouls committed, challenges. Lower = more intense press. Also compute a "pressures included" variant and store the standard one as `ppda`.
3. **Passing network**: nodes = starters until first substitution or red card (standard convention — document it); node position = average location of that player's completed passes; edge weight = count of completed passes A→B; keep edges with count ≥ 3.
4. **Defensive activity grid**: bin all defensive actions + pressures into a 12×8 grid over the 120×80 pitch (normalized direction), store counts.
5. **Field tilt** = team's completed passes in the attacking third ÷ (both teams' completed passes in their respective attacking thirds) × 100.

Each metric module MUST have unit tests with a small fixture of synthetic events where the expected value is hand-computed.

---

## 7. API contract (Spring Boot)

Base path `/api/v1`. All responses JSON, DTOs — never expose entities.

```
GET /matches?competitionId=&seasonId=          -> match list
GET /matches/{matchId}                         -> match detail
GET /matches/{matchId}/formation?teamId=&phase=&period=
GET /matches/{matchId}/ppda?teamId=&period=
GET /matches/{matchId}/passing-network?teamId=
GET /matches/{matchId}/defensive-activity?teamId=
GET /matches/{matchId}/field-tilt?teamId=&period=
GET /matches/{matchId}/summary                 -> all metrics for both teams in one payload
POST /matches/{matchId}/report                 -> generates (or returns cached) LLM tactical report
POST /agent/chat                               -> { conversationId?, message } -> agent reply (see §8)
```

Errors: RFC 7807 problem+json. Config via env vars (`DB_URL`, `DB_USER`, `DB_PASSWORD`, `ANTHROPIC_API_KEY`). Include OpenAPI via springdoc.

---

## 8. AI layer (inside `/api`)

### 8.1 Report generation (`ReportService`)
- Input: full `/summary` payload for a match.
- Call Anthropic Messages API (model configurable via env, default `claude-sonnet-4-6`, `max_tokens` 1500).
- System prompt: professional football tactical analyst; write a concise report (~300 words) covering formations, pressing intensity (interpret PPDA vs. a stated baseline of ~11), territorial dominance (field tilt), and key passing structures; **only reference numbers present in the provided data — never invent statistics**; output Markdown with short sections.
- Cache result in `match_report`; regenerate only with `?force=true`.

### 8.2 Agentic analyst (`AgentService`)
- Anthropic Messages API **tool use** loop (max 8 tool-call rounds, then force a final answer).
- Tools exposed to the model (each maps to an internal service method):
  - `list_matches(competition_name?)`
  - `get_match_summary(match_id)`
  - `get_formation(match_id, team_id, phase, period?)`
  - `get_ppda(match_id, team_id, period?)`
  - `get_passing_network(match_id, team_id)`
  - `get_field_tilt(match_id, team_id, period?)`
  - `compare_teams(match_id)` — returns both teams' metrics side by side
- Conversation state: in-memory store keyed by `conversationId` (v1 is single-user; note the limitation).
- System prompt: answer only from tool results; if data is missing, say so; keep answers short and analytical; when the user asks in Polish, answer in Polish.
- The agent must handle multi-step questions, e.g. *"How did the press change between halves?"* → two `get_ppda` calls (period 1 and 2) → comparison in prose.

---

## 9. Frontend (`/web`)

- Pages: **MatchList** (pick competition → match), **MatchDashboard** (per match: formation pitch, passing network pitch, defensive heatmap, PPDA + field-tilt stat cards, "Generate report" button rendering Markdown), **AgentChat** (chat UI over `/agent/chat`, streaming not required in v1).
- Pitch rendering: a reusable `<Pitch>` SVG component (120×80 viewBox with standard pitch markings) with overlay children (formation dots + jersey numbers, network nodes/edges scaled by weight, heatmap cells with opacity by count).
- Visual style: dark theme, professional analytics-tool look (think club software, not a consumer app). Keep dependencies minimal: React Query for data fetching, no heavy chart library — SVG is enough.

---

## 10. Phases & acceptance criteria

### Phase 0 — Scaffold
Repo structure from §3, `docker-compose.yml` with Postgres 16, `.env.example`, README skeleton, Python project with lint (ruff) + pytest, Spring Boot app boots with health endpoint, Vite app renders placeholder.
**Accept:** `docker compose up db` works; `pytest`, `mvn test`, `npm run build` all pass (even if trivially).

### Phase 1 — Ingestion
`python -m pipeline.cli ingest --competition "UEFA Euro" --season 2024` loads competitions, matches, events into Postgres per §5.
**Accept:** row counts logged; ~50+ matches for Euro 2024; spot-check one known match's score against StatsBomb data; re-running ingest is idempotent.

### Phase 2 — Metrics
Implement all five metric modules per §6 + `compute` CLI command writing metric tables.
**Accept:** unit tests with hand-computed fixtures pass for each metric; computed PPDA values for real matches fall in a sane range (roughly 3–30); formation positions land within pitch bounds.

### Phase 3 — Static viz (fallback artifact)
`plot` CLI command exports PNGs (formation, passing network, defensive heatmap) via mplsoccer for a given match.
**Accept:** three readable PNGs generated for one Euro 2024 match, committed under `docs/examples/`.

### Phase 4 — REST API
All GET endpoints of §7 with DTOs, OpenAPI, integration tests against a test Postgres (Testcontainers).
**Accept:** `mvn verify` green; `/matches/{id}/summary` returns both teams' full metric payloads.

### Phase 5 — Frontend dashboard
MatchList + MatchDashboard with SVG pitch overlays.
**Accept:** a user can pick a match and see formation, passing network, heatmap, and stat cards rendered from live API data.

### Phase 6 — AI report
ReportService + `POST /report` + frontend report view.
**Accept:** generated report references only real numbers from the summary payload (manual check); cached on second call.

### Phase 7 — Agentic analyst
AgentService with tool-use loop + AgentChat page.
**Accept:** the agent correctly answers (with visible tool calls in server logs): (a) "Compare the pressing intensity of both teams in match X", (b) "How did team Y's press change between the first and second half?", (c) a question in Polish, answered in Polish.

### Phase 8 — Optional: custom xG model
Only if explicitly requested later. Train gradient boosting on open-data shots (features: distance, angle, body part, play pattern); evaluate with log-loss/calibration; expose per-shot xG.

---

## 11. Engineering standards

- Conventional commits; one PR-sized commit per logical step.
- Python: type hints, ruff, pytest. Java: standard Spring layering (controller → service → repository), no business logic in controllers. TS: strict mode.
- Secrets only via env; `ANTHROPIC_API_KEY` never committed or logged.
- README must end with: setup instructions (3 commands max to run the demo), screenshots, and a short "metric definitions" section mirroring §6.

---

## 12. Parallel execution plan (Claude Code orchestration)

Rules for how this project may be built with parallel subagents. If you are the orchestrating agent, follow these constraints exactly.

### 12.1 Frozen contracts
Sections **§5 (DB schema), §6 (metric definitions), §7 (API contract)** are frozen. **No agent — main or sub — may modify them.** If any agent believes a contract change is necessary, STOP all work and ask the human. These contracts are what makes parallel work safe; changing one mid-flight invalidates other agents' work.

### 12.2 What runs sequentially (single agent, main session)
- **Phase 0 (scaffold)** — shared foundation, one owner.
- **Phase 1 (ingestion)** — writes the raw schema everything depends on.
- **Phase 2 setup** — before fanning out: main agent creates `pipeline/tests/fixtures/` with the shared synthetic-events fixture and the metric-module interface (function signature each module must expose, e.g. `compute(match_id, session) -> writes metric rows`).
- **Phases 6 and 7 (AI layer)** — both live in `api/src/.../ai/`; Phase 7 reuses Phase 6 plumbing. Sequential.
- **All integration gates** (see 12.5).

### 12.3 Fan-out A — inside Phase 2 (subagents, same working tree)
After 12.2 setup, spawn **up to 5 parallel subagents**, one per metric module:

| Subagent | Owns (may write ONLY these files) |
|---|---|
| metrics-formation | `pipeline/src/pipeline/metrics/formation.py`, `pipeline/tests/test_formation.py` |
| metrics-ppda | `.../metrics/ppda.py`, `pipeline/tests/test_ppda.py` |
| metrics-passing-network | `.../metrics/passing_network.py`, `pipeline/tests/test_passing_network.py` |
| metrics-defensive | `.../metrics/defensive_activity.py`, `pipeline/tests/test_defensive_activity.py` |
| metrics-field-tilt | `.../metrics/field_tilt.py`, `pipeline/tests/test_field_tilt.py` |

Each subagent receives: its §6 definition verbatim, the shared fixture path, the module interface, and the Phase 2 acceptance criteria. Each returns: file paths written + its test results. No subagent touches `cli.py`, `db.py`, `models.py`, or another module's files. Main agent then wires modules into `cli.py compute` and runs the full suite.

### 12.4 Fan-out B — Phases 3, 4, 5 in parallel (worktree isolation)
After Phase 2 is accepted, these three phases have zero file overlap and may run as **parallel agents in isolated git worktrees** (one branch per agent):

| Agent | Worktree scope | Notes |
|---|---|---|
| viz-agent | `pipeline/` (viz module + CLI plot command only) | Phase 3 |
| api-agent | `api/` only | Phase 4; reads real Postgres populated in Phase 2 |
| web-agent | `web/` only | Phase 5; builds against §7 contract using MSW/mock fixtures until api-agent merges — mock responses MUST match §7 field names exactly |

Hard rule: no parallel agent edits root-level files (`docker-compose.yml`, `.env.example`, `README.md`, `SPEC.md`) — root changes are proposed in the agent's summary and applied by the main agent after merge.

### 12.5 Integration gates (main agent, after each fan-out)
1. Merge branches one at a time into main; resolve conflicts (there should be none if ownership was respected — a conflict means a boundary violation, investigate before resolving).
2. Run the full check: `pytest` + `mvn verify` + `npm run build`.
3. Re-run the phase acceptance criteria from §10 on the merged result.
4. Only then proceed to the next phase or fan-out.

### 12.6 Cost & sanity limits
- Max 5 concurrent subagents (Fan-out A), max 3 concurrent worktree agents (Fan-out B). Do not nest fan-outs.
- Subagents doing mechanical, well-specified work (metric modules with exact formulas) may run on a smaller/cheaper model; the orchestrator and integration gates stay on the primary model.
- If any subagent fails its own tests twice, return the task to the main session instead of retrying in isolation.
