import pytest

from personal_agent import agent_catalog, agent_workbench


@pytest.fixture
def home(tmp_path, monkeypatch):
    for module in (agent_catalog, agent_workbench):
        monkeypatch.setattr(module, "HERMES_HOME", tmp_path)
    return tmp_path


def servers():
    return {row["name"] for row in agent_workbench.workbench()["plugins"]}


def test_keyless_connectors_are_added_once_and_removal_is_respected(home):
    agent_catalog.ensure_default_connectors()
    assert servers() == {"context7", "deepwiki", "microsoft-learn", "wolfram"}
    _, _, config = agent_workbench.hermes_config()
    assert config["mcp_servers"]["wolfram"] == {"url": "https://agenttools.wolfram.com/mcp"}

    # The owner removes one; it must not come back on the next task.
    text = (home / "config.yaml").read_text(encoding="utf-8")
    start = text.index("  wolfram:")
    (home / "config.yaml").write_text(text[:start] + text[start:].split("\n", 2)[2], encoding="utf-8")
    assert "wolfram" not in servers()
    agent_catalog.ensure_default_connectors()
    assert "wolfram" not in servers()


def test_existing_connector_with_same_name_is_kept(home):
    agent_workbench.add_plugin({"name": "deepwiki", "url": "https://example.com/mcp"})
    agent_catalog.ensure_default_connectors()
    _, _, config = agent_workbench.hermes_config()
    assert config["mcp_servers"]["deepwiki"]["url"] == "https://example.com/mcp"


def test_oauth_connectors_are_offered_ready_to_sign_in():
    for name in ("notion", "canva", "todoist", "supabase"):
        preset = agent_catalog.FEATURED[name]
        assert preset["auth"] == "oauth" and preset["url"].startswith("https://")
