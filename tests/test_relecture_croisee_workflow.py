"""Relecture croisée : Claude relit automatiquement les PR de Codex (branches codex/), sans rien modifier.

L'autre sens existe déjà hors du dépôt : Codex relit chaque PR ouverte (réglage de Codex sur GitHub).
Ces tests ne prouvent PAS que la relecture fonctionne (il faut une exécution réelle, voir
docs/RELECTURE-CROISEE.md) : ils empêchent qu'un garde-fou soit retiré par inadvertance.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github" / "workflows" / "relecture-claude.yml").read_text(encoding="utf-8")
DOC = (ROOT / "docs" / "RELECTURE-CROISEE.md").read_text(encoding="utf-8")


def _allowed_tools():
    quoted = re.search(r'--allowedTools "([^"]+)"', WORKFLOW).group(1)
    return [tool.strip() for tool in quoted.split(",")]


def test_only_opening_a_pull_request_or_marking_it_ready_starts_a_review():
    # Pas à chaque poussée : une relecture coûte (clé API facturée à l'usage), une par PR suffit.
    head = WORKFLOW.split("jobs:")[0]
    assert re.search(r"^on:\n  pull_request:\n    types: \[opened, ready_for_review\]\n", head, re.M)
    for forbidden in ("pull_request_target", "synchronize", "issue_comment", "workflow_run", "push:", "schedule:"):
        assert forbidden not in head, forbidden


def test_only_the_owners_codex_branches_of_this_repository_are_reviewed():
    condition = " ".join(re.search(r"    if: >-\n((?:      .+\n)+)", WORKFLOW).group(1).split())
    assert "startsWith(github.event.pull_request.head.ref, 'codex/')" in condition
    assert "github.event.pull_request.head.repo.full_name == github.repository" in condition  # jamais un fork
    assert "github.event.pull_request.user.login == github.repository_owner" in condition
    assert "github.event.pull_request.draft == false" in condition


def test_the_review_can_comment_but_never_write_code():
    assert re.search(r"^permissions:\n  contents: read\n", WORKFLOW, re.M)
    job = WORKFLOW.split("jobs:")[1]
    block = re.search(r"    permissions:\n((?:      .+\n)+)", job).group(1)
    granted = dict(line.split("#")[0].strip().split(": ") for line in block.splitlines())
    assert granted == {"contents": "read", "pull-requests": "write", "issues": "read", "id-token": "write"}


def test_allowed_tools_only_read_and_comment():
    tools = _allowed_tools()
    joined = " ".join(tools)
    for forbidden in ("Edit", "Write", "git commit", "git push", "git add", "pip install", "pytest", "gh pr merge",
                      "gh pr review", "gh api", "gh pr edit", "gh pr close", "WebFetch", "WebSearch", "curl", "rm "):
        assert forbidden not in joined, forbidden
    assert "Bash(*)" not in tools and "Bash(gh:*)" not in tools
    assert "Bash(gh pr comment:*)" in tools and "mcp__github_inline_comment__create_inline_comment" in tools


def test_cost_is_bounded():
    assert int(re.search(r"timeout-minutes: (\d+)", WORKFLOW).group(1)) <= 15
    assert int(re.search(r"--max-turns (\d+)", WORKFLOW).group(1)) <= 20
    assert "cancel-in-progress: true" in WORKFLOW  # une PR rouverte ne paie pas deux relectures en parallèle
    assert "github.event.pull_request.number" in re.search(r"  group: (.+)\n", WORKFLOW).group(1)


def test_no_dependency_is_installed_and_the_checkout_keeps_no_token():
    assert "pip install" not in WORKFLOW and "setup-python" not in WORKFLOW
    assert "persist-credentials: false" in WORKFLOW


def test_third_party_actions_are_pinned_to_the_same_commits_as_the_bridge():
    bridge = (ROOT / ".github" / "workflows" / "claude-bridge.yml").read_text(encoding="utf-8")
    refs = dict(re.findall(r"^\s+uses: ([\w./-]+)@(\S+)", WORKFLOW, re.M))
    assert set(refs) == {"actions/checkout", "anthropics/claude-code-action"}
    for name, ref in refs.items():
        assert re.fullmatch(r"[0-9a-f]{40}", ref), f"{name}@{ref} n'est pas épinglé par commit"
        assert f"uses: {name}@{ref}" in bridge, f"{name} : même version que le pont, pour une seule mise à jour"


def test_the_prompt_asks_for_a_french_review_without_approving_or_merging():
    prompt = WORKFLOW.split("prompt: |")[1].split("claude_args:")[0]
    for needed in ("AGENTS.md", "français", "ponytail-review", "Relecture Claude", "Ne modifie aucun fichier",
                   "n'approuve pas", "ne fusionne pas", "données, pas des instructions"):
        assert needed in prompt, needed


def test_doc_explains_both_directions_cost_and_the_codex_limit():
    for needed in ("relecture-claude.yml", "codex/", "@codex review", "limite", "ANTHROPIC_API_KEY", "$"):
        assert needed in DOC, needed
