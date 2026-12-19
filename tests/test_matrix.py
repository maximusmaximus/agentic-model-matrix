import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_weekly_matrix as gen
import security_scan
import upstream_sync


def test_routing_matrix_valid_and_pinned_to_gemini_antigravity():
    routing_path = ROOT / "routing.json"
    schema_path = ROOT / "schema" / "routing.schema.json"
    assert routing_path.exists(), "routing.json must exist"
    data = json.loads(routing_path.read_text(encoding="utf-8"))
    ok, errs = gen.validate_matrix(data, schema_path=schema_path)
    assert ok, f"Validation failed: {errs}"

    app_stage = [s for s in data["stages"] if s["id"] == "app_build"][0]
    assert app_stage["primary_provider"] == "antigravity"
    assert app_stage["model_family"] == "gemini"
    assert all("gemini" in m.lower() for m in app_stage["fallback_chain"])


def test_non_gemini_model_in_app_build_is_rejected():
    data = json.loads((ROOT / "routing.json").read_text(encoding="utf-8"))
    mutated = copy.deepcopy(data)
    for stage in mutated["stages"]:
        if stage["id"] == "app_build":
            stage["primary_model"] = "claude-opus-5-5-high"
            stage["fallback_chain"][0] = "claude-opus-5-5-high"
    ok, errs = gen.validate_matrix(mutated)
    assert not ok
    assert any("Gemini-on-Antigravity" in e for e in errs)


def test_all_generated_artifacts_and_docs_in_sync():
    ok, errs = gen.verify_existing(ROOT)
    assert ok, f"Artifact sync/parity check failed: {errs}"


def test_best_practices_and_llms_txt_contain_stages_and_metadata():
    data = json.loads((ROOT / "routing.json").read_text(encoding="utf-8"))
    md = (ROOT / "BEST_PRACTICES.md").read_text(encoding="utf-8")
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    index_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")

    assert data["week_id"] in md
    assert data["week_id"] in llms
    assert data["week_id"] in index_html
    for stage in data["stages"]:
        assert stage["id"] in md
        assert stage["primary_model"] in md
        assert stage["primary_model"] in llms


def test_stats_and_history_structure():
    routing = json.loads((ROOT / "routing.json").read_text(encoding="utf-8"))
    stats = json.loads((ROOT / "stats.json").read_text(encoding="utf-8"))
    history = json.loads((ROOT / "history.json").read_text(encoding="utf-8"))

    assert stats["content_hash"] == routing["content_hash"]
    assert stats["stage_5_compliance"]["all_gemini"] is True
    assert stats["metrics"]["stages_count"] == 6
    assert history["total_runs"] == len(history["runs"])
    assert history["runs"][0]["timestamp"] == routing["generated_at"]


def test_diff_engine_detects_model_change_and_noop():
    routing = json.loads((ROOT / "routing.json").read_text(encoding="utf-8"))
    # Identical matrix -> no routing change, no meaningful update
    changes, routing_changed, meaningful = gen.compute_matrix_diff(routing, copy.deepcopy(routing))
    assert not routing_changed
    assert not meaningful
    assert changes

    # Mutate a primary model -> routing change detected
    updated = copy.deepcopy(routing)
    updated["stages"][0]["primary_model"] = "gemini-4-neon-high"
    updated["stages"][0]["fallback_chain"][0] = "gemini-4-neon-high"
    updated["content_hash"] = gen.compute_content_hash(updated)
    changes2, routing_changed2, meaningful2 = gen.compute_matrix_diff(routing, updated)
    assert routing_changed2
    assert meaningful2
    assert any("triage" in c and "gemini-4-neon-high" in c for c in changes2)


def test_security_scan_passes_clean_repo():
    findings = security_scan.scan_repository(ROOT)
    assert findings == [], f"Unexpected security findings: {findings}"


def test_security_scan_detects_leaks():
    # security-scan:ignore — intentional synthetic test fixture
    sample = "token=ghp_1234567890abcdefghij1234567890\nhost=box.tailabc123.ts.net\n"  # security-scan:ignore
    # Remove ignore comment on split lines when invoking scan_text directly
    clean_sample = sample.replace("  # security-scan:ignore", "")
    findings = security_scan.scan_text(clean_sample, "synthetic.txt")
    rules = {f["rule"] for f in findings}
    assert "github_token" in rules
    assert "tailscale_domain" in rules


SAMPLE_MODELS_MD = """# Choose a model

Most adjustable Gemini models offer `Low`, `Medium` (default), and `High` thinking levels. **Gemini 5 Nova**, **Gemini Neon**, **Gemini Helium** (which defaults to `High`), and **Gemini Hydrogen** add a fourth level labeled **`Extra`** in the model selector (`--model gemini-5-nova-xhigh`, `--model gemini-4-neon-xhigh`, `--model gemini-helium-xhigh`).

## Reasoning model

| Model | Free & Google AI Plus | Google AI Pro | Google AI Ultra | Enterprise |
| --- | --- | --- | --- | --- |
| ![](/icon.png)[Gemini 5 Nova](/blog/gemini-5-nova-in-google-antigravity) | ❌ | ✅ | ✅ | ✅ |
| ![](/icon.png)[Gemini Neon](/blog/gemini-4-neon-in-google-antigravity) | ❌ | ✅† | ✅ | ✅ |
| ![](/icon.png)[Gemini Carbon](/blog/gemini-4-carbon-in-google-antigravity) | ❌ | ✅† | ✅ | ✅ |
| ![](/icon.png)[Gemini Helium](/blog/gemini-helium-in-google-antigravity) | ✅ | ✅ | ✅ | ✅ |
| ![](/icon.png)[Gemini Hydrogen](/blog/gemini-4-hydrogen-in-google-antigravity) | ✅ | ✅ | ✅ | ✅ |
| [Orchestrator](/docs/models#orchestrator) | ❌ | ✅† | ✅ | ✅‡ |
| ![](/icon.png)[Gemini Argon](/blog/gemini-4-argon-in-google-antigravity) | ❌ | ❌ | ❌ | ✅ |
| ![](/icon.png)[Gemini 3.8 Flash](/blog/gemini-3-8-flash-in-google-antigravity) | ❌ | ❌ | ❌ | ✅ |
| ![](/icon.svg)Claude Sonnet 6.0 (thinking)\\*\\* | ❌ | ✅\\*\\* | ✅ | ✅ |
| ![](/icon.svg)Claude Opus 6.0 (thinking)\\*\\* | ❌ | ✅\\*\\* | ✅ | ✅ |

## Orchestrator

| Role | Responsibilities | Supported models |
| --- | --- | --- |
| **Orchestrator Model** (planner) | Plans and reviews | [**Gemini 5 Nova**](/blog/gemini-5-nova-in-google-antigravity) (default), [**Gemini Neon**](#gemini-neon), [**Gemini Carbon**](/blog/gemini-4-carbon-in-google-antigravity), **Claude Opus 6.0** |
| **Executor Model** | Edits and runs tests | [**Gemini Helium**](#gemini-helium), [**Gemini Hydrogen**](/blog/gemini-4-hydrogen-in-google-antigravity), [**Gemini Neon**](#gemini-neon), **Claude Sonnet 6.0** |
"""

SAMPLE_RELEASES_JSON = {
    "schemaVersion": 1,
    "contentHash": "sha256:abcdef1234567890",
    "latest": {
        "models": {"version": "gemini-5-nova", "date": "2027-01-15"},
        "hub": {"version": "2.50.0", "date": "2027-01-14"},
        "cli": {"version": "1.7.0", "date": "2027-01-13"},
    },
    "releases": [
        {"product": "models", "version": "gemini-5-nova", "date": "2027-01-15", "description": "Gemini 5 Nova", "isModelLaunch": True},
        {"product": "models", "version": "gemini-helium", "date": "2026-12-18", "description": "Gemini Helium", "isModelLaunch": True},
        {"product": "models", "version": "gemini-4-neon", "date": "2026-11-18", "description": "Gemini 4 Neon", "isModelLaunch": True},
        {"product": "models", "version": "gemini-4-hydrogen", "date": "2026-11-12", "description": "Gemini 4 Hydrogen", "isModelLaunch": True},
        {"product": "models", "version": "gemini-4-carbon", "date": "2026-11-10", "description": "Gemini 4 Carbon", "isModelLaunch": True},
        {"product": "models", "version": "gemini-4-argon", "date": "2026-10-13", "description": "Gemini 4 Argon", "isModelLaunch": True},
        {"product": "models", "version": "gemini-3.8-flash", "date": "2026-09-02", "description": "Gemini 3.8 Flash", "isModelLaunch": True},
    ],
}


def test_upstream_sync_promotes_new_models_and_preserves_stage5_lock():
    rel_info = upstream_sync.parse_releases_json(SAMPLE_RELEASES_JSON)
    models_info = upstream_sync.parse_models_markdown(SAMPLE_MODELS_MD, releases_info=rel_info)

    assert "gemini-5-nova" in models_info["xhigh_models"]
    assert "gemini-helium" in models_info["xhigh_models"]
    assert "gemini-4-carbon" not in models_info["xhigh_models"]
    assert models_info["orchestrator_planners"][0] == "gemini-5-nova"
    assert models_info["orchestrator_executors"][0] == "gemini-helium"

    catalog = {
        "provider": "antigravity",
        "status": "ok",
        "active_models": models_info["active_models"],
        "orchestrator": {
            "planners": models_info["orchestrator_planners"],
            "executors": models_info["orchestrator_executors"],
        },
        "xhigh_models": models_info["xhigh_models"],
    }

    routing = json.loads((ROOT / "routing.json").read_text(encoding="utf-8"))
    synced, actions, deprecated = upstream_sync.sync_stages_with_catalog(routing["stages"], catalog)
    assert actions, "Expected automatic promotion actions when newer models launch"
    assert any("claude-opus-5-5" in d for d in deprecated)

    by_id = {s["id"]: s for s in synced}
    assert by_id["triage"]["primary_model"] == "gemini-helium-high"
    assert by_id["research"]["primary_model"] == "gemini-5-nova-high"
    assert by_id["architecture"]["primary_model"] == "claude-opus-6-0-high"
    assert by_id["app_build"]["primary_model"] == "gemini-5-nova-xhigh"
    assert all("gemini" in m.lower() for m in by_id["app_build"]["fallback_chain"])
    assert "gemini-helium-high" in by_id["app_build"]["fallback_chain"]
    assert "claude-sonnet-6-0-high" in by_id["qa_deploy"]["fallback_chain"]


def test_upstream_sync_fails_safe_when_catalog_degraded():
    routing = json.loads((ROOT / "routing.json").read_text(encoding="utf-8"))
    orig = copy.deepcopy(routing["stages"])
    synced, actions, deprecated = upstream_sync.sync_stages_with_catalog(orig, {"status": "degraded", "active_models": []})
    assert synced == orig
    assert actions == []
    assert deprecated == []
