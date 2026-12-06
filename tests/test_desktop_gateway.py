import threading
import time

from personal_agent import agent_catalog, desktop_app


def record_calls(monkeypatch, tmp_path, delay):
    monkeypatch.setattr(desktop_app, "APP_HOME", tmp_path)
    calls = []

    def cli(*args, **_):
        calls.append(args[1] + ":start")
        time.sleep(delay)
        calls.append(args[1] + ":end")
        return ""

    monkeypatch.setattr(agent_catalog, "cli", cli)
    return calls


def test_stop_waits_for_a_warm_up_still_starting(monkeypatch, tmp_path):
    calls = record_calls(monkeypatch, tmp_path, 0.3)
    warm = threading.Thread(target=desktop_app.warm_hermes_gateway)
    warm.start()
    time.sleep(0.05)
    desktop_app.stop_hermes_gateway()
    warm.join()
    # A stop that overtakes the start would leave a gateway behind.
    assert calls == ["ensure:start", "ensure:end", "stop:start", "stop:end"]


def test_a_new_window_warms_up_only_after_the_old_one_stopped(monkeypatch, tmp_path):
    calls = record_calls(monkeypatch, tmp_path, 0.3)
    closing = threading.Thread(target=desktop_app.stop_hermes_gateway)
    closing.start()
    time.sleep(0.05)
    desktop_app.warm_hermes_gateway()
    closing.join()
    assert calls == ["stop:start", "stop:end", "ensure:start", "ensure:end"]
