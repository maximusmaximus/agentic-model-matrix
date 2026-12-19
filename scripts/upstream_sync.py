#!/usr/bin/env python3
"""
upstream_sync.py — Live upstream model catalog fetcher and policy-locked stage sync
for maximusmaximus/agentic-model-matrix.

Consumes official, public, unauthenticated Antigravity structured feeds:
  - https://antigravity.google/api/releases.json  (structured JSON release ledger)
  - https://antigravity.google/docs/models.md     (official Markdown model & Orchestrator catalog)

Zero external dependencies (Python standard library only). Fails safe: if an upstream
endpoint is unavailable or changes layout unexpectedly, the curated baseline in
sources.yaml is preserved untouched and a degraded status is recorded.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Set, Tuple

DEFAULT_RELEASES_API_URL = "https://antigravity.google/api/releases.json"
DEFAULT_MODELS_MD_URL = "https://antigravity.google/docs/models.md"
USER_AGENT = "agentic-model-matrix-ci/1.2 (+https://github.com/maximusmaximus/agentic-model-matrix)"

EFFORT_SUFFIX_RE = re.compile(r"-(low|medium|high|xhigh|max)$", re.IGNORECASE)
NON_CODING_MODEL_PREFIXES = ("nano-banana",)


def strip_effort_suffix(model_id: str) -> str:
    return EFFORT_SUFFIX_RE.sub("", model_id.strip())


def model_family(model_id: str) -> str:
    lower = model_id.lower()
    if "gemini" in lower:
        return "gemini"
    if "claude" in lower:
        return "claude"
    if "gpt" in lower or lower.startswith(("o1", "o3", "o4")):
        return "openai"
    return "other"


def _version_tuple(slug: str) -> Tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", slug)]
    return tuple(nums) if nums else (0,)


def _clean_md_text(cell: str) -> str:
    # Remove markdown images ![alt](url)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", cell)
    # Replace markdown links [label](url) with label
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Remove emphasis, footnote symbols, and escape backslashes
    text = text.replace("\\*", "").replace("*", "").replace("†", "").replace("‡", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _normalize_slug_from_name(name: str, known_release_versions: Set[str]) -> Optional[str]:
    clean = re.sub(r"\([^)]*\)", "", name).strip()
    clean = re.sub(r"\s+", " ", clean)
    lower = clean.lower()
    if not lower or lower == "orchestrator":
        return None

    # Claude naming: "Claude Opus 5.5" -> "claude-opus-5-5"
    m_claude = re.match(r"^claude\s+(opus|sonnet|haiku)\s+(\d+)(?:\.(\d+))?(?:\.(\d+))?", lower)
    if m_claude:
        tier = m_claude.group(1)
        parts = [p for p in m_claude.groups()[1:] if p is not None]
        return f"claude-{tier}-" + "-".join(parts)

    # Generic candidate slug
    candidate = re.sub(r"[^a-z0-9.]+", "-", lower).strip("-")
    if not candidate:
        return None

    # Match against official releases.json versions (handles gemini-4-neon vs gemini-neon and dot/dash)
    cand_norm = candidate.replace(".", "-")
    for ver in known_release_versions:
        ver_norm = ver.lower().replace(".", "-")
        if ver_norm == cand_norm:
            return ver.lower()
        # Match "gemini-neon" -> "gemini-4-neon"
        if ver_norm.startswith("gemini-") and cand_norm.startswith("gemini-"):
            ver_tail = re.sub(r"^gemini-\d+(?:-\d+)?-", "", ver_norm)
            cand_tail = re.sub(r"^gemini-\d+(?:-\d+)?-", "", cand_norm)
            if ver_tail and ver_tail == cand_tail and not re.search(r"\d", cand_norm):
                return ver.lower()

    return candidate


def _normalize_blog_slug(blog_href: str, known_release_versions: Set[str]) -> Optional[str]:
    m = re.search(r"/blog/([a-z0-9-]+?)(?:-in-google-antigravity)?/?$", blog_href.strip(), re.IGNORECASE)
    if not m:
        return None
    raw = m.group(1).lower()
    for ver in known_release_versions:
        if ver.lower().replace(".", "-") == raw.replace(".", "-"):
            return ver.lower()
    # Normalize "gemini-3-8-flash" -> "gemini-3.8-flash" if not in releases.json
    raw = re.sub(r"^(gemini-\d+)-(\d+)-(flash|pro)$", r"\1.\2-\3", raw)
    return raw


def _extract_markdown_section(md: str, heading_pattern: str) -> str:
    m = re.search(rf"^##\s+{heading_pattern}\s*$", md, flags=re.MULTILINE | re.IGNORECASE)
    if not m:
        return ""
    rest = md[m.end():]
    next_h2 = re.search(r"^##\s+", rest, flags=re.MULTILINE)
    return rest[:next_h2.start()] if next_h2 else rest


def _parse_markdown_table(section_text: str) -> List[List[str]]:
    rows: List[List[str]] = []
    in_table = False
    for raw_line in section_text.splitlines():
        line = raw_line.strip()
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells):
                in_table = True
                continue
            rows.append(cells)
            in_table = True
        elif in_table and rows:
            break
    return rows


def parse_releases_json(raw_json: Dict[str, Any]) -> Dict[str, Any]:
    """Extract latest versions and chronological model launches from Antigravity releases.json."""
    latest = raw_json.get("latest") or {}
    releases = raw_json.get("releases") or []

    model_launches: List[Dict[str, Any]] = []
    seen: Set[str] = set()
    for item in releases:
        if not isinstance(item, dict):
            continue
        if not (item.get("isModelLaunch") or item.get("product") == "models"):
            continue
        ver = str(item.get("version") or "").strip().lower()
        if not ver or ver in seen:
            continue
        seen.add(ver)
        model_launches.append({
            "id": ver,
            "name": str(item.get("description") or ver).strip(),
            "date": str(item.get("date") or "").strip(),
            "summary": str(item.get("summary") or "").strip(),
            "surfaces": list(item.get("surfaces") or []),
            "link": str(item.get("link") or item.get("url") or "").strip(),
        })

    model_launches.sort(key=lambda x: x.get("date") or "0000-00-00", reverse=True)

    def _brief_latest(key: str) -> Optional[Dict[str, str]]:
        obj = latest.get(key)
        if not isinstance(obj, dict) or not obj.get("version"):
            return None
        return {
            "version": str(obj.get("version", "")),
            "date": str(obj.get("date", "")),
        }

    return {
        "schema_version": raw_json.get("schemaVersion"),
        "content_hash": str(raw_json.get("contentHash") or ""),
        "latest_model": _brief_latest("models"),
        "latest_app": _brief_latest("hub"),
        "latest_cli": _brief_latest("cli"),
        "model_launches": model_launches,
    }


def parse_models_markdown(
    md_text: str,
    releases_info: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Parse official Antigravity models.md into active models, plan availability,
    xhigh thinking support, and Orchestrator planner/executor roles.
    """
    launches_by_id: Dict[str, Dict[str, Any]] = {}
    if releases_info:
        for item in releases_info.get("model_launches", []):
            launches_by_id[item["id"]] = item
    known_versions = set(launches_by_id.keys())

    # 1. Parse ## Reasoning model table
    reasoning_section = _extract_markdown_section(md_text, r"Reasoning\s+model")
    table_rows = _parse_markdown_table(reasoning_section)

    active_models: List[Dict[str, Any]] = []
    name_to_slug: Dict[str, str] = {}

    if len(table_rows) >= 2:
        headers = [h.lower() for h in table_rows[0]]
        for order_idx, row in enumerate(table_rows[1:], start=1):
            if not row:
                continue
            model_cell = row[0]
            display_name = _clean_md_text(model_cell)
            if not display_name or display_name.lower() == "orchestrator":
                continue

            blog_match = re.search(r"\]\((/blog/[^)]+)\)", model_cell)
            blog_href = blog_match.group(1) if blog_match else ""
            slug = _normalize_blog_slug(blog_href, known_versions) if blog_href else None
            if not slug:
                slug = _normalize_slug_from_name(display_name, known_versions)
            if not slug or slug.startswith(NON_CODING_MODEL_PREFIXES):
                continue

            plans = {"free_plus": False, "pro": False, "ultra": False, "enterprise": False}
            for col_idx, cell_val in enumerate(row[1:], start=1):
                if col_idx >= len(headers):
                    break
                h = headers[col_idx]
                available = "✅" in cell_val
                if "free" in h or "plus" in h:
                    plans["free_plus"] = available
                elif "ultra" in h:
                    plans["ultra"] = available
                elif "pro" in h:
                    plans["pro"] = available
                elif "enterprise" in h:
                    plans["enterprise"] = available

            launch_meta = launches_by_id.get(slug, {})
            entry = {
                "id": slug,
                "display_name": display_name,
                "family": model_family(slug),
                "plans": plans,
                "broadly_available": bool(plans["free_plus"] or plans["pro"] or plans["ultra"]),
                "release_date": launch_meta.get("date") or None,
                "supports_xhigh": False,
                "roles": [],
                "table_order": order_idx,
            }
            active_models.append(entry)

            # Register display name variants for later role & xhigh matching
            base_display = re.sub(r"\([^)]*\)", "", display_name).strip().lower()
            name_to_slug[base_display] = slug
            name_to_slug[display_name.lower()] = slug
            if launch_meta.get("name"):
                name_to_slug[launch_meta["name"].lower()] = slug

    models_by_id = {m["id"]: m for m in active_models}

    def _resolve_mentions(text: str) -> List[str]:
        found: List[str] = []
        # 1. Explicit blog slugs inside links
        for m in re.finditer(r"\]\((/blog/[^)]+)\)", text):
            slug = _normalize_blog_slug(m.group(1), known_versions)
            if slug and slug in models_by_id and slug not in found:
                found.append(slug)
        # 2. Match known display names (longest first)
        plain = _clean_md_text(text).lower()
        for disp in sorted(name_to_slug.keys(), key=len, reverse=True):
            if disp and re.search(rf"(?<![a-z0-9]){re.escape(disp)}(?![a-z0-9])", plain):
                slug = name_to_slug[disp]
                if slug not in found:
                    found.append(slug)
        # 3. Match inline slugs like gemini-4-neon or claude-opus-5-5
        for m in re.finditer(r"\b((?:gemini|claude)-[a-z0-9]+(?:[.-][a-z0-9]+)+)\b", plain):
            cand = strip_effort_suffix(m.group(1))
            if cand in models_by_id and cand not in found:
                found.append(cand)
        return found

    # 2. Detect xhigh ("Extra") support
    xhigh_slugs: Set[str] = set()
    # Explicit CLI flags like --model gemini-4-neon-xhigh
    for m in re.finditer(r"--model\s+([a-z0-9.-]+)-xhigh\b", md_text, re.IGNORECASE):
        slug = m.group(1).lower()
        if slug in models_by_id:
            xhigh_slugs.add(slug)

    # Sentences specifically listing models that add the Extra / xhigh thinking level
    for line in md_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("*", "-", "|")):
            continue
        for sent in re.split(r"(?<=[.!?])\s+", stripped):
            if re.search(r"(?:fourth\s+level|adds?\s+.*?extra|support\w*\s+.*?xhigh)", sent, re.IGNORECASE):
                for slug in _resolve_mentions(sent):
                    xhigh_slugs.add(slug)

    # Per-model ### subsections mentioning Extra/xhigh in Thinking levels
    for sub in re.finditer(r"^###\s+(.+?)\s*$(.*?)(?=^##|\Z)", md_text, flags=re.MULTILINE | re.DOTALL):
        heading = sub.group(1).strip()
        body = sub.group(2)
        if re.search(r"thinking\s+levels.*?(extra|xhigh)", body, re.IGNORECASE | re.DOTALL):
            for slug in _resolve_mentions(heading):
                xhigh_slugs.add(slug)

    for slug in xhigh_slugs:
        if slug in models_by_id:
            models_by_id[slug]["supports_xhigh"] = True

    # 3. Parse ## Orchestrator table (planner vs executor roles)
    orch_section = _extract_markdown_section(md_text, r"Orchestrator")
    orch_rows = _parse_markdown_table(orch_section)
    planners: List[str] = []
    executors: List[str] = []

    if len(orch_rows) >= 2:
        for row in orch_rows[1:]:
            if len(row) < 3:
                continue
            role_cell = _clean_md_text(row[0]).lower()
            models_cell = row[2]
            # Parse comma-separated items in order so Orchestrator default order is preserved
            ordered_slugs: List[str] = []
            for part in models_cell.split(","):
                for slug in _resolve_mentions(part):
                    if slug not in ordered_slugs:
                        ordered_slugs.append(slug)

            if "planner" in role_cell or "orchestrator model" in role_cell:
                for slug in ordered_slugs:
                    if slug not in planners:
                        planners.append(slug)
                    if slug in models_by_id and "planner" not in models_by_id[slug]["roles"]:
                        models_by_id[slug]["roles"].append("planner")
            elif "executor" in role_cell:
                for slug in ordered_slugs:
                    if slug not in executors:
                        executors.append(slug)
                    if slug in models_by_id and "executor" not in models_by_id[slug]["roles"]:
                        models_by_id[slug]["roles"].append("executor")

    md_sha256 = hashlib.sha256(md_text.encode("utf-8")).hexdigest()[:16]
    return {
        "models_md_hash": md_sha256,
        "active_models": active_models,
        "orchestrator_planners": planners,
        "orchestrator_executors": executors,
        "xhigh_models": sorted(xhigh_slugs),
    }


def _http_get_text(url: str, timeout_sec: int = 12) -> Tuple[Optional[str], Optional[int], Optional[str], float]:
    t0 = time.monotonic()
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            elapsed = round((time.monotonic() - t0) * 1000.0, 1)
            return raw, int(resp.status), None, elapsed
    except urllib.error.HTTPError as exc:
        elapsed = round((time.monotonic() - t0) * 1000.0, 1)
        return None, int(exc.code), f"HTTPError({exc.code})", elapsed
    except Exception as exc:
        elapsed = round((time.monotonic() - t0) * 1000.0, 1)
        return None, None, type(exc).__name__, elapsed


def fetch_upstream_catalog(
    releases_url: str = DEFAULT_RELEASES_API_URL,
    models_md_url: str = DEFAULT_MODELS_MD_URL,
    timeout_sec: int = 12,
) -> Dict[str, Any]:
    """
    Fetch and parse official Antigravity releases.json and docs/models.md.
    Returns a structured catalog dict with status ('ok' | 'degraded').
    """
    errors: List[str] = []
    releases_info: Dict[str, Any] = {}
    models_info: Dict[str, Any] = {}

    rel_raw, rel_code, rel_err, rel_ms = _http_get_text(releases_url, timeout_sec=timeout_sec)
    if rel_raw:
        try:
            releases_info = parse_releases_json(json.loads(rel_raw))
        except Exception as exc:
            errors.append(f"releases.json parse error: {type(exc).__name__}")
    else:
        errors.append(f"releases.json fetch failed: {rel_err or rel_code}")

    md_raw, md_code, md_err, md_ms = _http_get_text(models_md_url, timeout_sec=timeout_sec)
    if md_raw:
        try:
            models_info = parse_models_markdown(md_raw, releases_info=releases_info)
        except Exception as exc:
            errors.append(f"models.md parse error: {type(exc).__name__}")
    else:
        errors.append(f"models.md fetch failed: {md_err or md_code}")

    active_models = models_info.get("active_models", [])
    status = "ok" if (active_models and not errors) else "degraded"

    return {
        "provider": "antigravity",
        "status": status,
        "errors": errors,
        "feeds": {
            "releases_api": {
                "url": releases_url,
                "http_status": rel_code,
                "latency_ms": rel_ms,
                "content_hash": releases_info.get("content_hash") or None,
            },
            "models_catalog": {
                "url": models_md_url,
                "http_status": md_code,
                "latency_ms": md_ms,
                "content_hash": models_info.get("models_md_hash") or None,
            },
        },
        "latest_versions": {
            "model": releases_info.get("latest_model"),
            "app": releases_info.get("latest_app"),
            "cli": releases_info.get("latest_cli"),
        },
        "active_models_count": len(active_models),
        "active_models": active_models,
        "orchestrator": {
            "planners": models_info.get("orchestrator_planners", []),
            "executors": models_info.get("orchestrator_executors", []),
        },
        "xhigh_models": models_info.get("xhigh_models", []),
        "recent_model_launches": releases_info.get("model_launches", [])[:8],
        "deprecated_in_previous_matrix": [],
        "auto_sync_actions": [],
    }


def _dedupe(items: List[str]) -> List[str]:
    seen: Set[str] = set()
    out: List[str] = []
    for x in items:
        if x and x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _tier_id(slug: str, preferred_effort: str, xhigh_set: Set[str]) -> str:
    if preferred_effort == "xhigh":
        return f"{slug}-xhigh" if slug in xhigh_set else f"{slug}-high"
    return f"{slug}-{preferred_effort}"


def sync_stages_with_catalog(
    stages: List[Dict[str, Any]],
    catalog: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], List[str], List[str]]:
    """
    Apply policy-locked, role-driven model promotion from the live Antigravity catalog.

    Returns (updated_stages, auto_sync_actions, deprecated_models).
    Fail-safe: if the catalog is degraded or missing planner/executor pools,
    returns stages unchanged.
    """
    updated = copy.deepcopy(stages)
    if not catalog or catalog.get("status") != "ok":
        return updated, [], []

    active_models: List[Dict[str, Any]] = catalog.get("active_models", [])
    if len(active_models) < 3:
        return updated, [], []

    models_by_id = {m["id"]: m for m in active_models}
    active_slugs = set(models_by_id.keys())
    xhigh_set = set(catalog.get("xhigh_models", []))
    planners_raw = catalog.get("orchestrator", {}).get("planners", [])
    executors_raw = catalog.get("orchestrator", {}).get("executors", [])

    # Detect any models previously referenced that disappeared from live models.md
    deprecated: List[str] = []
    for st in stages:
        for mid in [st.get("primary_model", "")] + list(st.get("fallback_chain", [])):
            base = strip_effort_suffix(mid)
            if base and base not in active_slugs and mid not in deprecated:
                deprecated.append(mid)

    def _gemini_sort_key(slug: str) -> Tuple[str, int]:
        m = models_by_id[slug]
        return (m.get("release_date") or "0000-00-00", -int(m.get("table_order", 999)))

    def _claude_sort_key(slug: str) -> Tuple[Tuple[int, ...], int]:
        m = models_by_id[slug]
        return (_version_tuple(slug), -int(m.get("table_order", 999)))

    # Gemini planners: broadly available Gemini models in Orchestrator planners (newest first)
    gemini_planners = sorted(
        [
            s for s in planners_raw
            if s in models_by_id
            and models_by_id[s]["family"] == "gemini"
            and models_by_id[s]["broadly_available"]
        ],
        key=_gemini_sort_key,
        reverse=True,
    )

    # Gemini fast/focused executors: broadly available Gemini models in Orchestrator executors
    # that are dedicated executors (not in planners), newest first (e.g. gemini-helium, gemini-4-hydrogen)
    planner_set = set(gemini_planners)
    gemini_executors = sorted(
        [
            s for s in executors_raw
            if s in models_by_id
            and models_by_id[s]["family"] == "gemini"
            and models_by_id[s]["broadly_available"]
            and s not in planner_set
        ],
        key=_gemini_sort_key,
        reverse=True,
    )

    # Enterprise/legacy Gemini deep fallbacks (split into non-flash high-capacity vs flash)
    used_gemini = set(gemini_planners) | set(gemini_executors)
    gemini_flash = sorted(
        [s for s in active_slugs if s not in used_gemini and models_by_id[s]["family"] == "gemini" and "flash" in s],
        key=_gemini_sort_key,
        reverse=True,
    )
    gemini_other = sorted(
        [
            s for s in active_slugs
            if s not in used_gemini
            and models_by_id[s]["family"] == "gemini"
            and "flash" not in s
            and not s.startswith("gemini-3.1")
        ],
        key=_gemini_sort_key,
        reverse=True,
    )

    # Claude planners (Opus) & executors (Sonnet)
    claude_planners = sorted(
        [
            s for s in active_slugs
            if models_by_id[s]["family"] == "claude"
            and (s in planners_raw or "opus" in s)
        ],
        key=_claude_sort_key,
        reverse=True,
    )
    claude_executors = sorted(
        [
            s for s in active_slugs
            if models_by_id[s]["family"] == "claude"
            and (s in executors_raw or "sonnet" in s)
        ],
        key=_claude_sort_key,
        reverse=True,
    )

    # Fail-safe guard: require at least 1 Gemini planner and 1 Gemini executor before mutating stages
    if not gemini_planners or not gemini_executors:
        return updated, [], deprecated

    top_g_plan = gemini_planners[0]
    alt_g_plan = gemini_planners[1] if len(gemini_planners) > 1 else None

    target_chains: Dict[str, List[str]] = {}

    # Stage 1 (triage): fast high-efficiency Gemini executors -> mid-effort planner -> flash fallback
    s1 = [_tier_id(m, "high", xhigh_set) for m in gemini_executors[:2]]
    s1.append(_tier_id(top_g_plan, "medium", xhigh_set))
    if gemini_flash:
        s1.append(_tier_id(gemini_flash[0], "high", xhigh_set))
    target_chains["triage"] = _dedupe(s1)

    # Stage 2 (research): frontier Gemini planners -> Claude Sonnet fallback
    s2 = [_tier_id(m, "high", xhigh_set) for m in gemini_planners[:2]]
    if claude_executors:
        s2.append(_tier_id(claude_executors[0], "high", xhigh_set))
    else:
        s2.append(_tier_id(gemini_executors[0], "high", xhigh_set))
    target_chains["research"] = _dedupe(s2)

    # Stage 3 (consensus_specs): frontier Gemini planner -> Claude Sonnet -> 2nd Gemini planner
    s3 = [_tier_id(top_g_plan, "high", xhigh_set)]
    if claude_executors:
        s3.append(_tier_id(claude_executors[0], "high", xhigh_set))
    if alt_g_plan:
        s3.append(_tier_id(alt_g_plan, "high", xhigh_set))
    target_chains["consensus_specs"] = _dedupe(s3)

    # Stage 4 (architecture): frontier Claude Opus -> 2nd Gemini planner -> top Gemini planner (xhigh)
    s4: List[str] = []
    if claude_planners:
        s4.append(_tier_id(claude_planners[0], "high", xhigh_set))
    if alt_g_plan:
        s4.append(_tier_id(alt_g_plan, "high", xhigh_set))
    s4.append(_tier_id(top_g_plan, "xhigh", xhigh_set))
    target_chains["architecture"] = _dedupe(s4)

    # Stage 5 (app_build): HARD LOCK — 100% Gemini on Antigravity
    s5 = [_tier_id(top_g_plan, "xhigh", xhigh_set)]
    if alt_g_plan:
        s5.append(_tier_id(alt_g_plan, "high", xhigh_set))
    s5.append(_tier_id(top_g_plan, "high", xhigh_set))
    s5.extend(_tier_id(m, "high", xhigh_set) for m in gemini_executors[:2])
    if gemini_other:
        s5.append(_tier_id(gemini_other[0], "high", xhigh_set))
    s5 = [m for m in _dedupe(s5) if "gemini" in m.lower()]
    target_chains["app_build"] = s5

    # Stage 6 (qa_deploy): frontier Gemini planner -> newest Gemini executors -> Claude Sonnet
    s6 = [_tier_id(top_g_plan, "high", xhigh_set)]
    s6.extend(_tier_id(m, "high", xhigh_set) for m in gemini_executors[:2])
    if claude_executors:
        s6.append(_tier_id(claude_executors[0], "high", xhigh_set))
    target_chains["qa_deploy"] = _dedupe(s6)

    actions: List[str] = []
    for st in updated:
        sid = st.get("id")
        new_chain = target_chains.get(sid)
        if not new_chain or len(new_chain) < 2:
            continue
        # Double-check Stage 5 hard invariant
        if sid == "app_build" and not all("gemini" in m.lower() for m in new_chain):
            continue

        old_primary = st.get("primary_model")
        old_chain = list(st.get("fallback_chain") or [])
        new_primary = new_chain[0]

        if new_primary != old_primary or new_chain != old_chain:
            st["primary_model"] = new_primary
            st["fallback_chain"] = new_chain
            if new_primary != old_primary:
                actions.append(
                    f"Auto-synced stage `{sid}` primary model from live Antigravity catalog: `{old_primary}` -> `{new_primary}`"
                )
            else:
                added = [m for m in new_chain if m not in old_chain]
                removed = [m for m in old_chain if m not in new_chain]
                detail_parts = []
                if added:
                    detail_parts.append("added " + ", ".join(f"`{m}`" for m in added))
                if removed:
                    detail_parts.append("removed " + ", ".join(f"`{m}`" for m in removed))
                detail = "; ".join(detail_parts) or "reordered tiers"
                actions.append(f"Auto-synced stage `{sid}` fallback chain from live catalog ({detail})")

    return updated, actions, deprecated
