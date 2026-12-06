import json

import pytest

from personal_agent import agent_catalog, hindsight_memory, voice_common

CONFIG = {"port": 4321, "key": "k" * 40, "bank": "vault-abc123"}
SETTINGS = {
    "mode": "local_external",
    "api_url": "http://127.0.0.1:4321",
    "api_key": CONFIG["key"],
    "bank_id": "agent-abc123",
    "recall_additional_banks": ["vault-abc123"],
    "recall_types": ["observation", "world", "experience"],
}


@pytest.fixture
def hermes(tmp_path, monkeypatch):
    home = tmp_path / "hermes"
    calls, banks, seen = [], [], []

    def cli(*args, **_):
        calls.append(args)
        if args[:2] == ("plugins", "install"):
            # Hermes reads the provider settings as soon as the plugin is installed.
            seen.append(json.loads((home / "hindsight" / "config.json").read_text(encoding="utf-8")))
            (home / "plugins" / "hindsight").mkdir(parents=True)
        return "ok"

    monkeypatch.setattr(voice_common, "HERMES_HOME", home)
    monkeypatch.setattr(agent_catalog, "cli", cli)
    monkeypatch.setattr(hindsight_memory, "configuration", lambda root: CONFIG)
    monkeypatch.setattr(
        hindsight_memory, "request", lambda config, method, *_, **__: banks.append((config["bank"], method))
    )
    return home, calls, banks, seen


def test_prepare_installs_with_local_settings_and_leaves_provider_off(hermes, tmp_path):
    home, calls, banks, seen = hermes
    hindsight_memory.prepare_hermes(tmp_path)
    assert seen == [SETTINGS]
    assert calls == [
        ("plugins", "install", "--yes-deps", "--enable", "--", "hindsight"),
        ("pm", "install"),
        ("config", "set", "memory.provider", ""),
    ]
    assert banks == []
    calls.clear()
    hindsight_memory.prepare_hermes(tmp_path)
    assert calls == []


def test_running_a01_never_installs_and_connects_once_plugin_exists(hermes, tmp_path):
    home, calls, banks, _ = hermes
    assert hindsight_memory.connect_hermes(CONFIG) is False
    assert calls == [] and banks == []

    hindsight_memory.prepare_hermes(tmp_path)
    calls.clear()
    assert hindsight_memory.connect_hermes(CONFIG) is True
    assert banks == [("agent-abc123", "PUT")]
    assert calls == [("config", "set", "memory.provider", "hindsight")]
    assert json.loads((home / "hindsight" / "config.json").read_text(encoding="utf-8")) == SETTINGS

    calls.clear()
    assert hindsight_memory.connect_hermes(CONFIG) is True
    assert calls == [] and banks == [("agent-abc123", "PUT")]


def test_failed_dependency_install_is_retried_then_given_up(hermes, tmp_path, monkeypatch):
    home, calls, _, _ = hermes
    install = agent_catalog.cli

    def offline(*args, **kw):
        if args[:2] == ("pm", "install"):
            calls.append(args)
            raise ValueError("files are locked")
        return install(*args, **kw)

    monkeypatch.setattr(agent_catalog, "cli", offline)
    for _ in range(hindsight_memory.PREPARE_ATTEMPTS):
        with pytest.raises(ValueError):
            hindsight_memory.prepare_hermes(tmp_path)
        assert not (home / "plugins" / "hindsight").exists()
        assert calls[-1] == ("config", "set", "memory.provider", "")
    calls.clear()
    hindsight_memory.prepare_hermes(tmp_path)  # offline machines must not stall every start
    assert calls == []
    assert hindsight_memory.connect_hermes(CONFIG) is False


def test_interrupted_install_only_finishes_dependencies(hermes, tmp_path):
    home, calls, _, _ = hermes
    (home / "plugins" / "hindsight").mkdir(parents=True)
    assert hindsight_memory.connect_hermes(CONFIG) is False
    hindsight_memory.prepare_hermes(tmp_path)
    assert calls == [("pm", "install"), ("config", "set", "memory.provider", "")]
    assert hindsight_memory.connect_hermes(CONFIG) is True


class _Vault:
    def __init__(self, root):
        self.root, self.lock = root, __import__("threading").Lock()

    def _load(self):
        return {"sources": {}}


@pytest.mark.parametrize("fresh", [True, False])
def test_sync_warms_a_freshly_started_server_once(tmp_path, monkeypatch, fresh):
    calls = []
    monkeypatch.setattr(hindsight_memory, "configuration", lambda root: CONFIG)
    monkeypatch.setattr(hindsight_memory, "service", lambda root, config: fresh)
    monkeypatch.setattr(hindsight_memory, "connect_hermes", lambda config: True)
    monkeypatch.setattr(hindsight_memory, "request", lambda config, method, route, *_, **__: calls.append(route))
    hindsight_memory.sync(_Vault(tmp_path))
    # A cold server blocks ~20 s loading its models; pay that here, not in the owner's first chat.
    assert calls.count("/memories/recall") == (1 if fresh else 0)
