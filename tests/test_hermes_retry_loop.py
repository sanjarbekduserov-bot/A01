import asyncio
from datetime import datetime, timedelta

import pytest

from personal_agent import hermes_tasks

FAILURE = "{} ERROR agent.chat_completion_helpers: Streaming failed before delivery: Error code: 400\n"


def write_log(tmp_path, monkeypatch, stamps):
    monkeypatch.setattr(hermes_tasks, "HERMES_HOME", tmp_path)
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "agent.log").write_text(
        "".join(FAILURE.format(stamp.strftime("%Y-%m-%d %H:%M:%S,000")) for stamp in stamps), encoding="utf-8")


def test_a_burst_of_provider_failures_is_a_retry_loop(tmp_path, monkeypatch):
    start = datetime.now() - timedelta(seconds=30)
    write_log(tmp_path, monkeypatch, [start + timedelta(seconds=i) for i in range(20)])
    assert hermes_tasks.provider_retry_loop(start)


@pytest.mark.parametrize("offsets", [
    range(-200, -180),  # an old loop, before this run started
    range(0, 300, 30),  # occasional failures a normal retry recovers from
])
def test_scattered_or_earlier_failures_are_not_a_loop(tmp_path, monkeypatch, offsets):
    now = datetime.now()
    write_log(tmp_path, monkeypatch, [now - timedelta(seconds=300) + timedelta(seconds=i) for i in offsets])
    assert not hermes_tasks.provider_retry_loop(now - timedelta(seconds=100))


def test_missing_log_is_not_a_loop(tmp_path, monkeypatch):
    monkeypatch.setattr(hermes_tasks, "HERMES_HOME", tmp_path)
    assert not hermes_tasks.provider_retry_loop(datetime.now())


class Hung:
    returncode = None

    async def communicate(self, _):
        await asyncio.sleep(3600)


def test_watched_wait_stops_on_a_retry_loop(monkeypatch):
    monkeypatch.setattr(hermes_tasks, "LOOP_CHECK_SECONDS", 0.01)
    monkeypatch.setattr(hermes_tasks, "provider_retry_loop", lambda since: True)
    with pytest.raises(hermes_tasks.ProviderRetryLoop):
        asyncio.run(hermes_tasks.communicate_watched(Hung(), b"", 60))


def test_watched_wait_keeps_the_timeout(monkeypatch):
    monkeypatch.setattr(hermes_tasks, "LOOP_CHECK_SECONDS", 0.01)
    monkeypatch.setattr(hermes_tasks, "provider_retry_loop", lambda since: False)
    with pytest.raises(asyncio.TimeoutError):
        asyncio.run(hermes_tasks.communicate_watched(Hung(), b"", 0.05))
