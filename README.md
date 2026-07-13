# Team Shape Analyzer

A football tactical-analysis platform. It ingests [StatsBomb Open Data](https://github.com/statsbomb/open-data),
computes tactical metrics (formation shape, PPDA, passing networks, defensive activity, field tilt),
exposes them via a REST API, visualizes them on an SVG pitch, and layers AI on top
(auto-generated tactical reports + an agentic match analyst).

> See [SPEC.md](SPEC.md) for the authoritative, phased specification.

## Architecture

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

- **`pipeline/`** — Python 3.11+: downloads StatsBomb open data, computes all tactical metrics, writes raw events + precomputed metrics to Postgres.
- **`api/`** — Spring Boot 3.x / Java 21: read-only REST over the metric tables + the AI layer.
- **`web/`** — Vite + React + TypeScript: SVG pitch visualizations, report view, agent chat.

## Getting started (dev)

```bash
cp .env.example .env          # 1. configure env (add your ANTHROPIC_API_KEY)
docker compose up -d db       # 2. start PostgreSQL 16
```

### Pipeline (Python)

```bash
cd pipeline
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
pytest
```

### API (Spring Boot)

```bash
cd api
./mvnw test            # Maven wrapper — no local Maven install needed
./mvnw spring-boot:run # starts on http://localhost:8080, health at /actuator/health
```

### Web (React)

```bash
cd web
npm install
npm run dev            # dev server
npm run build          # production build
```

## Project status

Built in phases — see [SPEC.md §10](SPEC.md). **Phase 0 (scaffold) complete.**

## Metric definitions

See [SPEC.md §6](SPEC.md#6-metric-definitions-authoritative--implement-exactly). This section will be
expanded with the concrete formulas once the metric modules land (Phase 2).

## Data license & attribution

This project uses **StatsBomb Open Data**. Use is subject to the
[StatsBomb Open Data license](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf).
Attribution to StatsBomb is required — see their repository for terms.
