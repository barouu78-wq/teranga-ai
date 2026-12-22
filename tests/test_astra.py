"""Configuration des sous-agents Codex du dépôt Teranga AI."""
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODEX = ROOT / ".codex"


def test_astra_coordonne_deux_sous_agents_au_maximum():
    config = tomllib.loads((CODEX / "config.toml").read_text(encoding="utf-8"))
    assert config["model"] == "gpt-6-astra"
    assert "approval_policy" not in config and "sandbox_mode" not in config
    agents = config["agents"]
    assert agents["enabled"] is True
    assert agents["max_concurrent_threads_per_session"] == 2
    assert agents["default_subagent_model"] == "gpt-6-luna"
    for nom in ("explorer", "researcher", "worker", "tester", "reviewer"):
        role = tomllib.loads((CODEX / "agents" / f"{nom}.toml").read_text(encoding="utf-8"))
        assert role["name"] == nom and role["description"] and role["developer_instructions"]
        assert role["model"] == ("gpt-6-astra" if nom == "reviewer" else "gpt-6-luna")
        assert role["sandbox_mode"] == ("workspace-write" if nom in {"worker", "tester"} else "read-only")


def test_skill_astra_documente_et_sans_script():
    dossier = ROOT / ".agents" / "skills" / "astra-orchestrator"
    assert {p.name for p in dossier.iterdir()} == {"SKILL.md", "LICENSE"}
    skill = (dossier / "SKILL.md").read_text(encoding="utf-8")
    assert skill.startswith("---\nname: astra-orchestrator\ndescription: ")
    assert "AGENTS.md" in skill and "donvito/codex-astra-luna-orchestrator" in skill
    assert "Apache License" in (dossier / "LICENSE").read_text(encoding="utf-8")
    assert "| `astra-orchestrator` |" in (ROOT / "AGENTS.md").read_text(encoding="utf-8")
