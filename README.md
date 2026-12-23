# Agentic Model Matrix

[![CI](https://github.com/maximusmaximus/agentic-model-matrix/actions/workflows/ci.yml/badge.svg)](https://github.com/maximusmaximus/agentic-model-matrix/actions/workflows/ci.yml)
[![Weekly Matrix Update](https://github.com/maximusmaximus/agentic-model-matrix/actions/workflows/weekly-matrix.yml/badge.svg)](https://github.com/maximusmaximus/agentic-model-matrix/actions/workflows/weekly-matrix.yml)
[![Deploy GitHub Pages](https://github.com/maximusmaximus/agentic-model-matrix/actions/workflows/pages.yml/badge.svg)](https://github.com/maximusmaximus/agentic-model-matrix/actions/workflows/pages.yml)
[![Live Dashboard](https://img.shields.io/badge/Live_Dashboard-GitHub_Pages-38bdf8?logo=githubpages)](https://maximusmaximus.github.io/agentic-model-matrix/)
[![Stage 5 Policy](https://img.shields.io/badge/Stage_5_app__build-Gemini_on_Antigravity-34d399)](#hard-policies)

CI-automated **Coding Best Practices** and **6-Stage SDLC Model Routing Matrix** designed for both **human engineering teams** and **autonomous AI agents**.

- **Live Interactive Dashboard:** https://maximusmaximus.github.io/agentic-model-matrix/
- **Agent Discovery (`llms.txt`):** https://maximusmaximus.github.io/agentic-model-matrix/llms.txt
- **Playbook & Rationale:** [`BEST_PRACTICES.md`](BEST_PRACTICES.md) · **Update Ledger:** [`CHANGELOG.md`](CHANGELOG.md)

---

## Live Matrix Status & Latest Updates

<!-- MATRIX_LIVE_STATS:START -->
> **Last Updated:** `2026-12-23T22:54:35Z` · **Week:** `2026-W52` · **Sources:** `8/8 (100%)` (avg `172 ms`) · **CI Runs:** `40` · **Hash:** `1061aa9c5e5a`
> **Live Antigravity Sync:** Latest Launch `gemini-helium` (2026-12-18) · App `v2.43.0` · CLI `v1.5.30` · `11` active models tracked

| Stage | Phase | Primary Model | Effort | `agy` Mode | Fallback Chain |
| --- | --- | --- | --- | --- | --- |
| 1. `triage` | Transcript Triage & Signal Classification | `gemini-helium-high` | `medium` | `plan` | `gemini-helium-high` → `gemini-4-hydrogen-high` → `gemini-4-neon-medium` → `gemini-3.8-flash-high` |
| 2. `research` | Deep Research & Technical Tradeoff Synthesis | `gemini-4-neon-high` | `high` | `plan` | `gemini-4-neon-high` → `gemini-4-carbon-high` → `claude-sonnet-5-5-high` |
| 3. `consensus_specs` | Consensus Promotion & Requirements Specification | `gemini-4-neon-high` | `high` | `plan` | `gemini-4-neon-high` → `claude-sonnet-5-5-high` → `gemini-4-carbon-high` |
| 4. `architecture` | System Architecture & Edge/Storage Blueprint | `claude-opus-5-5-high` | `high` | `plan` | `claude-opus-5-5-high` → `gemini-4-carbon-high` → `gemini-4-neon-xhigh` |
| 5. `app_build` 🔒 | Full-Stack Web App Implementation (Gemini on Antigravity) | `gemini-4-neon-xhigh` | `xhigh` | `accept-edits` | `gemini-4-neon-xhigh` → `gemini-4-carbon-high` → `gemini-4-neon-high` → `gemini-helium-high` → `gemini-4-hydrogen-high` → `gemini-4-argon-high` |
| 6. `qa_deploy` | Verification, Security Scan & Cloudflare Deployment | `gemini-4-neon-high` | `high` | `accept-edits` | `gemini-4-neon-high` → `gemini-helium-high` → `gemini-4-hydrogen-high` → `claude-sonnet-5-5-high` |

### Latest Changes & Updates

- **`2026-12-23T22:54:35Z`** (`2026-W52`, `ci-schedule`): Upstream update detected on `antigravity-releases-api` (Last-Modified: Wed, 23 Dec 2026 22:42:53 GMT); Upstream update detected on `antigravity-models-catalog` (Last-Modified: Wed, 23 Dec 2026 22:42:58 GMT); Upstream update detected on `antigravity-docs` (Last-Modified: Wed, 23 Dec 2026 22:43:00 GMT) (+1 more)
- **`2026-12-23T13:45:14Z`** (`2026-W52`, `ci-schedule`): Upstream update detected on `antigravity-releases-api` (Last-Modified: Wed, 23 Dec 2026 08:14:26 GMT); Upstream update detected on `antigravity-models-catalog` (Last-Modified: Wed, 23 Dec 2026 08:14:33 GMT); Upstream update detected on `antigravity-docs` (Last-Modified: Wed, 23 Dec 2026 08:14:35 GMT) (+3 more)
- **`2026-12-22T23:03:50Z`** (`2026-W52`, `ci-schedule`): Upstream update detected on `antigravity-releases-api` (Last-Modified: Tue, 22 Dec 2026 21:56:33 GMT); Upstream update detected on `antigravity-models-catalog` (Last-Modified: Tue, 22 Dec 2026 21:56:37 GMT); Upstream update detected on `antigravity-docs` (Last-Modified: Tue, 22 Dec 2026 21:56:39 GMT) (+3 more)
- **`2026-12-22T13:57:37Z`** (`2026-W52`, `ci-schedule`): Upstream update detected on `antigravity-releases-api` (Last-Modified: Tue, 22 Dec 2026 08:57:31 GMT); Upstream update detected on `antigravity-models-catalog` (Last-Modified: Tue, 22 Dec 2026 08:57:35 GMT); Upstream update detected on `antigravity-docs` (Last-Modified: Tue, 22 Dec 2026 08:57:37 GMT) (+2 more)
- **`2026-12-22T00:32:19Z`** (`2026-W52`, `ci-schedule`): Upstream update detected on `antigravity-releases-api` (Last-Modified: Mon, 21 Dec 2026 21:15:07 GMT); Upstream update detected on `antigravity-models-catalog` (Last-Modified: Mon, 21 Dec 2026 21:15:10 GMT); Upstream update detected on `antigravity-docs` (Last-Modified: Mon, 21 Dec 2026 21:15:12 GMT) (+1 more)
<!-- MATRIX_LIVE_STATS:END -->

---

## For AI Agents & Automation

Agents should discover capabilities via [`llms.txt`](https://maximusmaximus.github.io/agentic-model-matrix/llms.txt) and consume the static JSON API directly (no authentication required; CORS-enabled via GitHub Pages).

### Machine-Readable Endpoints

| Artifact | Purpose | GitHub Pages (CORS API) | Raw GitHub (`main`) |
| --- | --- | --- | --- |
| **`routing.json`** | Authoritative 6-stage routing, effort, CLI modes & fallback chains | [pages/routing.json](https://maximusmaximus.github.io/agentic-model-matrix/routing.json) | [raw/routing.json](https://raw.githubusercontent.com/maximusmaximus/agentic-model-matrix/main/routing.json) |
| **`stats.json`** | Live source health, latencies, model distribution & Stage 5 compliance | [pages/stats.json](https://maximusmaximus.github.io/agentic-model-matrix/stats.json) | [raw/stats.json](https://raw.githubusercontent.com/maximusmaximus/agentic-model-matrix/main/stats.json) |
| **`history.json`** | Chronological CI run ledger with structured change summaries | [pages/history.json](https://maximusmaximus.github.io/agentic-model-matrix/history.json) | [raw/history.json](https://raw.githubusercontent.com/maximusmaximus/agentic-model-matrix/main/history.json) |
| **`routing.schema.json`** | JSON Schema (Draft 2020-12) validation contract | [pages/schema](https://maximusmaximus.github.io/agentic-model-matrix/schema/routing.schema.json) | [raw/schema](https://raw.githubusercontent.com/maximusmaximus/agentic-model-matrix/main/schema/routing.schema.json) |
| **`llms.txt`** | Compact agent manifest & live stage summary | [pages/llms.txt](https://maximusmaximus.github.io/agentic-model-matrix/llms.txt) | [raw/llms.txt](https://raw.githubusercontent.com/maximusmaximus/agentic-model-matrix/main/llms.txt) |
| **`BEST_PRACTICES.md`** | Full stage-by-stage engineering playbook | [pages/BEST_PRACTICES.md](https://maximusmaximus.github.io/agentic-model-matrix/BEST_PRACTICES.md) | [raw/BEST_PRACTICES.md](https://raw.githubusercontent.com/maximusmaximus/agentic-model-matrix/main/BEST_PRACTICES.md) |

### Quick Consumption Snippets

**Shell (`curl` + `jq`) — Query Stage 5 (`app_build`) routing:**

```bash
curl -sS https://maximusmaximus.github.io/agentic-model-matrix/routing.json | jq \
  '.stages[] | select(.id == "app_build") | {primary: .primary_model, fallbacks: .fallback_chain, effort, cli_mode}'
```

**Python — Load matrix and verify the Stage 5 Gemini-on-Antigravity lock:**

```python
import json, urllib.request

URL = "https://maximusmaximus.github.io/agentic-model-matrix/routing.json"
with urllib.request.urlopen(URL, timeout=10) as resp:
    matrix = json.load(resp)

app_build = next(s for s in matrix["stages"] if s["id"] == "app_build")
assert app_build["primary_provider"] == "antigravity"
assert app_build["model_family"] == "gemini"
assert all("gemini" in m.lower() for m in app_build["fallback_chain"])
```

**Git Submodule — Pin inside a downstream repository:**

```bash
git submodule add https://github.com/maximusmaximus/agentic-model-matrix.git modules/model-matrix
git submodule update --init --remote modules/model-matrix
```

### Quota Step-Down Contract (Stage 5)

When executing `app_build` via Antigravity (`agy`), iterate through `fallback_chain` in order if a Gemini tier reaches a 5-hour or weekly quota limit while preserving the same `--conversation` ID so file state and context stay intact.

---

## For Humans

### Hard Policies

1. **Stage 5 (`app_build`) Lock:** Application implementation is strictly pinned to **Gemini models running on Antigravity (`agy`)** across `primary_model` and every entry in `fallback_chain`. CI and unit tests reject any non-Gemini model in Stage 5.
2. **PR-Gated CI Activation:** Automated updates always open a Pull Request, execute full CI verification (security scan, JSON Schema check, drift check, unit tests, and Pages build parity), and squash-merge to `main` only after every check passes.
3. **Zero-Leak Public Hygiene:** [`scripts/security_scan.py`](scripts/security_scan.py) scans the entire repository (including generated `docs/` artifacts) on every push, PR, and pre-commit hook to block tokens, private keys, Tailscale/RFC1918 addresses, local paths, and personal emails.

### Repository Layout

| Path | Role |
| --- | --- |
| [`sources.yaml`](sources.yaml) | Single source of truth for stage profiles, model chains, policies, and evaluation URLs |
| [`routing.json`](routing.json) | Generated machine-readable model routing matrix |
| [`stats.json`](stats.json) / [`history.json`](history.json) | Live probe telemetry, distribution stats, and chronological CI update ledger |
| [`BEST_PRACTICES.md`](BEST_PRACTICES.md) / [`CHANGELOG.md`](CHANGELOG.md) | Generated engineering playbook and automated diff ledger |
| [`llms.txt`](llms.txt) | Agent discovery manifest |
| [`schema/routing.schema.json`](schema/routing.schema.json) | JSON Schema Draft 2020-12 contract |
| [`scripts/generate_weekly_matrix.py`](scripts/generate_weekly_matrix.py) | Generator, live source prober, diff engine, README syncer, and `--check` validator |
| [`scripts/upstream_sync.py`](scripts/upstream_sync.py) | Live Antigravity `releases.json` & `models.md` catalog parser and policy-locked stage auto-promoter |
| [`scripts/build_site.py`](scripts/build_site.py) | Static GitHub Pages dashboard & API mirror builder (`docs/`) |
| [`scripts/security_scan.py`](scripts/security_scan.py) | Zero-leak security & PII scanner |
| [`docs/`](docs/) | Published GitHub Pages site (`index.html` + static JSON/Markdown mirrors) |

### Local Development & Verification

```bash
pip install -r requirements.txt

# Regenerate all artifacts and auto-sync latest upstream Antigravity models
python scripts/generate_weekly_matrix.py --root . --allow-live-fetch --sync-sources

# Verify schema, policy lock, artifact parity, zero-leak hygiene, and tests
python scripts/generate_weekly_matrix.py --root . --check
python scripts/security_scan.py --root .
pytest -v
```

---

## CI & Automated Publishing Pipeline

```mermaid
flowchart LR
    Cron["Twice-Daily 06:17 & 18:17 UTC\nor Manual Dispatch"] --> Gen["generate_weekly_matrix.py\n(--allow-live-fetch --sync-sources)"]
    Gen -->|"New model launch, upstream change,\nweek rollover, or force_update"| PR["Open PR\nchore/weekly-matrix-*"]
    PR --> CI["Reusable CI Verify (ci.yml)\nSecurity + Schema + Pytest + Site Parity"]
    CI -->|"All Checks Green"| Merge["Auto Squash-Merge\nto main"]
    Merge --> Build["Build & Verify\nPages Artifact"]
    Gen -->|"Pages drift detected\n(self-healing)"| Build
    Build --> Pages["Deploy GitHub Pages (3x Retry)\n+ Live Endpoint Verification"]
```

- **`.github/workflows/ci.yml`** — Reusable validation workflow running on every push to `main`, every PR, and via `workflow_call`: security scan, JSON Schema validation, artifact parity check, and `pytest`.
- **`.github/workflows/weekly-matrix.yml`** — Runs twice daily at `06:17` and `18:17 UTC` (off-peak minutes; Monday morning always refreshes the weekly baseline to prevent GitHub's 60-day cron auto-disable): pulls the live Antigravity `releases.json` & `models.md` catalog, auto-promotes newly launched models into `sources.yaml` while preserving Stage 5's Gemini lock, verifies via `ci.yml`, squash-merges cleanly, splits Pages artifact build/deploy with 3x retry + live CDN verification, and self-heals GitHub Pages drift even on no-change runs.
- **`.github/workflows/pages.yml`** — Publishes the verified `docs/` dashboard and static API to GitHub Pages on every push to `main` or manual dispatch, with artifact-visibility polling, 3x deploy retry, and live verification.
