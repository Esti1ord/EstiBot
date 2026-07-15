import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DOCS = (
    ROOT / "README.md",
    ROOT / "docs" / "README.md",
    ROOT / "docs" / "codegraph.md",
    ROOT / "docs" / "prompt-rollout-operations.md",
    ROOT / "docs" / "prompt-rollout-release-gates.md",
    ROOT / "docs" / "group-chat-prompt-evolution-plan.md",
    ROOT / "docs" / "group-chat-prompt-evolution-implementation-audit.md",
)
LOCAL_LINK_RE = re.compile(
    r"\[[^\]]+\]\((?!https?://|mailto:|#)([^)#]+?)(?:#[^)]+)?\)"
)
LONG_NUMBER_RE = re.compile(r"(?<![0-9A-Za-z])\d{8,12}(?![0-9A-Za-z])")
PRIVATE_PATH_RE = re.compile(r"(?:/home/|/root/|/Users/|[A-Za-z]:\\Users\\)")


def test_canonical_documentation_graph_and_index_exist():
    assert all(path.is_file() for path in PUBLIC_DOCS)
    codegraph = (ROOT / "docs" / "codegraph.md").read_text(encoding="utf-8")
    for owner in (
        "runtime.py", "conversation_state.py", "prompt_service.py",
        "prompt_rollout.py", "prompt_rollout_runtime.py", "style_learning/",
        "session_rhythm.py", "search/runtime.py", "generation_service.py",
        "model_output.py", "admin_view.py",
    ):
        assert owner in codegraph
    for relative in (
        "qq_hermes_bridge/runtime.py",
        "qq_hermes_bridge/conversation_state.py",
        "qq_hermes_bridge/prompt_service.py",
        "qq_hermes_bridge/prompt_rollout.py",
        "qq_hermes_bridge/prompt_rollout_runtime.py",
        "qq_hermes_bridge/session_rhythm.py",
        "qq_hermes_bridge/search/runtime.py",
        "qq_hermes_bridge/media.py",
        "qq_hermes_bridge/media_fetch.py",
        "qq_hermes_bridge/vision.py",
    ):
        assert (ROOT / relative).is_file(), relative


def test_stage_zero_docs_do_not_claim_later_release_acceptance():
    combined = "\n".join(path.read_text(encoding="utf-8") for path in PUBLIC_DOCS)
    assert "pinned legacy control" in combined
    assert "metadata-only social_v2 shadow" in combined
    assert "insufficient_evidence" in combined
    assert "Stage 1–4" in combined
    assert "one search, model and send path" in combined
    assert "Stage 1 is active" not in combined
    assert "release gate passed" not in combined.casefold()
    assert "human acceptance passed" not in combined.casefold()
    for stale in (
        "first four naturally occurring",
        "Only four naturally occurring",
        "four successful direct shadow",
        "首批 4 次自然 direct",
    ):
        assert stale not in combined
    gate_text = (ROOT / "docs" / "prompt-rollout-release-gates.md").read_text(encoding="utf-8")
    assert "23" in gate_text
    assert re.search(r"one\s+retry", gate_text)


def test_public_stage_zero_docs_hide_identifiers_and_private_paths():
    for path in PUBLIC_DOCS:
        text = path.read_text(encoding="utf-8")
        assert not LONG_NUMBER_RE.search(text), path
        assert not PRIVATE_PATH_RE.search(text), path
        assert "PROMPT_ROLLOUT_HMAC_SECRET=" not in text or "<private random value>" in text
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "STYLE_HINTS" not in readme
    assert "style_hint_for" not in readme
    assert "hash-selected" not in readme


def test_rollout_operations_include_complete_pinned_stage_zero_shape():
    operations = (ROOT / "docs" / "prompt-rollout-operations.md").read_text(encoding="utf-8")
    for key in (
        "PROMPT_ROLLOUT_GENERATION=<positive pinned generation>",
        "PROMPT_ROLLOUT_CONTROL_REPLY_STRATEGY=legacy",
        "PROMPT_ROLLOUT_TREATMENT_REPLY_STRATEGY=reply_brief",
        "PROMPT_ROLLOUT_ROLLBACK_REPLY_STRATEGY=legacy",
        "PROMPT_ROLLOUT_CONTROL_GENERATION=<positive pinned generation>",
        "PROMPT_ROLLOUT_ROLLBACK_GENERATION=<positive pinned generation>",
    ):
        assert key in operations


def test_codegraph_matches_proactive_search_then_live_plan_topology():
    codegraph = (ROOT / "docs" / "codegraph.md").read_text(encoding="utf-8")
    proactive = codegraph.split("## 3. Proactive flow", 1)[1].split("## 4.", 1)[0]
    assert proactive.index("one typed search execution") < proactive.index("resolve live rollout plan")
    assert "reply_brief treatment -> conversation_state proactive decision" in proactive
    assert "legacy control/rollback -> frozen legacy speech decision" in proactive
    assert "media.py / media_fetch.py / vision.py" in codegraph


def test_local_markdown_links_in_updated_docs_resolve():
    for source in PUBLIC_DOCS:
        text = source.read_text(encoding="utf-8")
        for raw_target in LOCAL_LINK_RE.findall(text):
            target = (source.parent / raw_target).resolve()
            assert target.is_file(), f"{source.relative_to(ROOT)} -> {raw_target}"
