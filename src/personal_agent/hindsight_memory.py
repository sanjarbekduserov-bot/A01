"""An authenticated, profile-local Hindsight index of the original knowledge vault."""

import hashlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

import psutil
from filelock import FileLock

from .setup_wizard import private_json

PACKAGE = "hindsight-api-slim[local-onnx,embedded-db]==1.3.1"
FLAGS = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
PREPARE_ATTEMPTS = 3


def configuration(root, create=False):
    path = root / "hindsight.json"
    if create:
        root.mkdir(parents=True, exist_ok=True)
    elif not path.is_file():
        return None
    with FileLock(str(path) + ".lock"):
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
        if create:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            value = dict(
                port=port,
                key=secrets.token_urlsafe(40),
                bank="vault-" + secrets.token_hex(12),
            )
            private_json(path, value)
            return value
    return None


def request(config, method, route, data=None, timeout=4):
    url = f"http://127.0.0.1:{config['port']}/v1/default/banks/{config['bank']}" + route
    payload = json.dumps(data).encode() if data is not None else None
    req = Request(
        url,
        data=payload,
        method=method,
        headers={
            "Authorization": "Bearer " + config["key"],
            "Content-Type": "application/json",
        },
    )
    with build_opener(ProxyHandler({})).open(req, timeout=timeout) as reply:
        return json.loads(reply.read() or b"{}")


def service(root, config):
    folder = root / "hindsight-runtime"
    bin_dir = folder / ("Scripts" if os.name == "nt" else "bin")
    executable = bin_dir / ("hindsight-api.exe" if os.name == "nt" else "hindsight-api")
    stamp = folder / "installed.txt"
    if not executable.is_file() or not stamp.is_file() or stamp.read_text() != PACKAGE:
        uv = shutil.which("uv")
        if not uv:
            raise RuntimeError("uv komponenti topilmadi.")
        if not (folder / "pyvenv.cfg").exists():
            subprocess.run(
                [uv, "venv", "--python", "3.11", str(folder)],
                check=True,
                timeout=300,
                creationflags=FLAGS,
            )
        python = bin_dir / ("python.exe" if os.name == "nt" else "python")
        subprocess.run(
            [uv, "pip", "install", "--python", str(python), PACKAGE],
            check=True,
            timeout=1800,
            creationflags=FLAGS,
        )
        stamp.write_text(PACKAGE)
    pid_file = root / "hindsight-process.json"
    if pid_file.is_file():
        info = json.loads(pid_file.read_text())
        try:
            proc = psutil.Process(info["pid"])
            if proc.create_time() == info["created"] and proc.is_running():
                return False
        except psutil.NoSuchProcess:
            pass
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("HINDSIGHT_API_") and k not in ("PYTHONPATH", "VIRTUAL_ENV")
    }
    env.update(
        HINDSIGHT_API_DATABASE_URL="pg0://" + config["bank"],
        HINDSIGHT_API_LLM_PROVIDER="none",
        HINDSIGHT_API_EMBEDDINGS_PROVIDER="onnx",
        HINDSIGHT_API_EMBEDDINGS_ONNX_MODEL_ID="intfloat/multilingual-e5-small",
        HINDSIGHT_API_RERANKER_PROVIDER="rrf",
        HINDSIGHT_API_TENANT_EXTENSION="hindsight_api.extensions.builtin.tenant:ApiKeyTenantExtension",
        HINDSIGHT_API_TENANT_API_KEY=config["key"],
        HF_HUB_DISABLE_SYMLINKS_WARNING="1",
    )
    with (root / "hindsight-startup.log").open("ab") as log:
        process = subprocess.Popen(
            [str(executable), "--host", "127.0.0.1", "--port", str(config["port"])],
            cwd=root,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            creationflags=FLAGS,
        )
    private_json(
        pid_file,
        dict(pid=process.pid, created=psutil.Process(process.pid).create_time()),
    )
    return True


def _hermes_settings(config):
    agent_bank = "agent-" + config["bank"].removeprefix("vault-")
    return agent_bank, dict(
        mode="local_external",
        api_url=f"http://127.0.0.1:{config['port']}",
        api_key=config["key"],
        bank_id=agent_bank,
        recall_additional_banks=[config["bank"]],
        # The local server runs without an LLM, so it never builds observations; recall raw facts too.
        recall_types=["observation", "world", "experience"],
    )


def prepare_hermes(root):
    """Install Hermes' Hindsight plugin before A01 starts Hermes: a running Hermes locks its packages on Windows."""
    from . import agent_catalog, voice_common

    config = configuration(root)
    folder = voice_common.HERMES_HOME / "hindsight"
    plugin = voice_common.HERMES_HOME / "plugins" / "hindsight"
    failures = folder / "a01-prepare-failures"
    tries = int(failures.read_text()) if failures.is_file() else 0
    # Launchers wait for this step, so an offline machine must not stall every start.
    if not config or (folder / "a01-prepared").is_file() or tries >= PREPARE_ATTEMPTS:
        return
    # Installing selects the provider at once, so local settings must exist first (never cloud mode).
    folder.mkdir(parents=True, exist_ok=True)
    private_json(folder / "config.json", _hermes_settings(config)[1])
    try:
        if not plugin.is_dir():  # a kept folder is an interrupted install: finish its dependencies
            agent_catalog.cli("plugins", "install", "--yes-deps", "--enable", "--", "hindsight", timeout=600)
        agent_catalog.cli("pm", "install", timeout=900)
    except ValueError:
        shutil.rmtree(plugin, ignore_errors=True)
        failures.write_text(str(tries + 1))
        raise
    finally:
        try:
            # connect_hermes selects it once the agent bank exists on the running server.
            agent_catalog.cli("config", "set", "memory.provider", "")
        except ValueError:
            pass
    (folder / "a01-prepared").write_text("ok")


def connect_hermes(config):
    """Point Hermes' own memory at this local server: its own bank, plus read-only vault recall."""
    from . import agent_catalog, voice_common

    home = voice_common.HERMES_HOME
    if not (home / "hindsight" / "a01-prepared").is_file():
        return False
    agent_bank, wanted = _hermes_settings(config)
    marker = home / "hindsight" / "a01-connected.json"
    if marker.is_file() and json.loads(marker.read_text(encoding="utf-8")) == wanted:
        return True
    request({**config, "bank": agent_bank}, "PUT", "", {"name": "A01 agent"}, timeout=120)
    marker.parent.mkdir(parents=True, exist_ok=True)
    private_json(home / "hindsight" / "config.json", wanted)
    agent_catalog.cli("config", "set", "memory.provider", "hindsight")
    private_json(marker, wanted)
    return True


def status(root):
    path = root / "hindsight-status.json"
    return (
        json.loads(path.read_text(encoding="utf-8"))
        if path.is_file()
        else {"phase": "off", "indexed": 0}
    )


def graph(root, data):
    from urllib.parse import urlencode

    config = configuration(root)
    if not config:
        return {'phase':'off','nodes':[],'edges':[]}
    entity_view = data.get('view') == 'entities'
    route = '/entities/graph' if entity_view else '/graph'
    params = {'limit':180}
    if not entity_view and data.get('query'):
        params['q'] = str(data['query'])[:160]
    try:
        result = request(config, 'GET', route + '?' + urlencode(params), timeout=12)
    except HTTPError as exc:
        if exc.code == 404:
            return {'phase':'empty','nodes':[],'edges':[]}
        raise RuntimeError('Hindsight grafigini yuklab bo‘lmadi.') from None
    except (OSError, URLError):
        return {'phase':status(root).get('phase','off'), 'unavailable':True, 'nodes':[], 'edges':[]}
    return {'phase':'ready', 'nodes':result.get('nodes', []), 'edges':result.get('edges', [])}


def sync(vault):
    root = vault.root
    config = configuration(root)
    if not config:
        return
    with FileLock(str(root / "hindsight-sync.lock"), timeout=0):
        ledger_path = root / "hindsight-index.json"
        ledger = json.loads(ledger_path.read_text()) if ledger_path.is_file() else {}

        def progress(phase, **details):
            private_json(
                root / "hindsight-status.json",
                dict(phase=phase, indexed=len(ledger), **details),
            )

        try:
            progress("starting")
            fresh = service(root, config)
            for attempt in range(31):
                try:
                    request(config, "PUT", "", {"name": "A01"})
                    break
                except HTTPError:
                    raise
                except URLError:
                    if attempt == 30:
                        raise
                    time.sleep(2)
            if fresh:
                # A cold server blocks ~20 s loading its models; pay that now, not in the owner's first chat.
                try:
                    request(config, "POST", "/memories/recall", {"query": "A01", "max_tokens": 1}, timeout=120)
                except (OSError, ValueError):
                    pass
            with vault.lock:
                sources = vault._load()["sources"]
            current = {
                sid: row
                for sid, row in sources.items()
                if row["current"] and not row["metadata"].get("forgotten")
            }
            for sid in sorted(ledger.keys() - current.keys()):
                try:
                    request(config, "DELETE", "/documents/" + sid)
                except HTTPError as error:
                    if error.code != 404:
                        raise
                del ledger[sid]
                private_json(ledger_path, ledger)
            skipped = 0
            for sid, row in current.items():
                digest = hashlib.sha256(row["content"].encode()).hexdigest()
                if ledger.get(sid) == digest:
                    continue
                progress("indexing", total=len(current))
                try:
                    request(
                        config,
                        "POST",
                        "/memories",
                        {
                            "items": [
                                {
                                    "content": row["content"],
                                    "document_id": sid,
                                    "context": row["title"],
                                    "metadata": {"source_id": sid},
                                }
                            ]
                        },
                        timeout=300,
                    )
                except HTTPError as error:
                    if error.code not in (400, 413, 422):
                        raise
                    skipped += 1
                    continue
                ledger[sid] = digest
                private_json(ledger_path, ledger)
            try:
                agent_memory = "ready" if connect_hermes(config) else "off"
            except (OSError, ValueError):
                # The vault index stays usable; the next sync retries the agent link.
                agent_memory = "retry"
            progress(
                "retry" if skipped else "ready", total=len(current), skipped=skipped,
                agent_memory=agent_memory,
            )
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            progress("retry", error=type(exc).__name__)


def recall(root, query):
    config = configuration(root)
    if not config:
        return []
    try:
        result = request(
            config,
            "POST",
            "/memories/recall",
            {"query": query[:8000], "max_tokens": 2000},
            timeout=8,
        )
        return result.get("results", [])
    except (OSError, ValueError):
        return []


def launch_sync(root):
    if not (root / "hindsight.json").is_file():
        return
    import sys
    from filelock import Timeout
    from .windows_identity import background_process_options

    lock = FileLock(str(root / "hindsight-sync.lock"), timeout=0)
    try:
        with lock:
            pass
    except Timeout:
        return
    subprocess.Popen(
        [sys.executable, "-m", "personal_agent.hindsight_memory"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        **background_process_options(),
    )


if __name__ == "__main__":
    import sys
    from .knowledge import Knowledge
    from filelock import Timeout

    if sys.argv[1:] == ["--prepare-hermes"]:
        from .agent_catalog import install_pending_dependencies
        from .voice_common import STATE

        # The launchers run this before A01 starts Hermes, the only time its packages are unlocked.
        try:
            install_pending_dependencies()
        finally:
            prepare_hermes(STATE)
        raise SystemExit
    try:
        sync(Knowledge())
    except Timeout:
        pass
