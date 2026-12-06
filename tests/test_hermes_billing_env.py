import pytest

from personal_agent import agent_catalog, voice_common

KEYS = ("ANTHROPIC_API_KEY", "ANTHROPIC_TOKEN", "OPENAI_API_KEY", "OPENROUTER_API_KEY")


@pytest.fixture
def secrets(tmp_path, monkeypatch):
    monkeypatch.setattr(voice_common, "APP_HOME", tmp_path)
    for name in KEYS:
        monkeypatch.setenv(name, "fixture-" + name)
    return monkeypatch


@pytest.mark.parametrize("provider, api, kept", [
    ("anthropic", False, None),  # Claude subscription login
    ("anthropic", True, "ANTHROPIC_API_KEY"),
    ("openrouter", False, "OPENROUTER_API_KEY"),
    ("openai-codex", False, None),
])
def test_hermes_sees_only_the_chosen_billing_key(secrets, provider, api, kept):
    secrets.setitem(voice_common.CONFIG, "hermes_provider", provider)
    secrets.setitem(voice_common.CONFIG, "anthropic_api_enabled", api)
    env = voice_common.hermes_environment()
    # Hermes pools every key it sees; a stray empty-balance key made it retry once a second.
    assert {name for name in KEYS if name in env} == ({kept} if kept else set())


def test_catalog_commands_start_hermes_with_the_same_filter(secrets, monkeypatch):
    secrets.setitem(voice_common.CONFIG, "hermes_provider", "anthropic")
    secrets.setitem(voice_common.CONFIG, "anthropic_api_enabled", False)
    seen = {}

    def run(args, env, **_):
        seen.update(env)
        return type("Done", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr(agent_catalog.subprocess, "run", run)
    agent_catalog.cli("gateway", "ensure")
    assert not any(name in seen for name in KEYS)
