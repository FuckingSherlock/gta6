"""runner-watch composes a report from fetched data and skips Telegram on dry run."""

import pytest
from worker.workflows.runner_watch import (
    RunnerWatchInput,
    WatchData,
    compose_report,
    fetch_runner_watch_data,
)

from tests.support.http_clients import patch_http_send

RELEASES = [
    {
        "tag_name": "v1.1.7",
        "name": "v1.1.7",
        "html_url": "https://github.com/gamingwithhomie/larp/releases/v1.1.7",
        "published_at": "2026-12-06T05:00:00Z",
        "body": "mouse buttons mappable, pipeline warm-up fix (FULL cache label)",
    }
]
ISSUE = {
    "title": "freezes with GPU 0%",
    "state": "open",
    "comments": 12,
    "html_url": "https://github.com/gamingwithhomie/larp/issues/537",
    "updated_at": "2026-12-06T06:00:00Z",
}
PORTWATCH = {
    "builds": {
        "larp": {
            "lab": {"score": 88.3},
            "byVendor": {"NVIDIA": {"fps": 26.5, "reports": 58}},
            "crashesPerHour": 1.42,
            "gta": {"ramGb": 18},
        }
    }
}


async def _fake_send(_client, request, **_kwargs):
    class Resp:
        def __init__(self, payload, status=200):
            self._payload = payload
            self.status_code = status

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f"HTTP {self.status_code}")

        def json(self):
            return self._payload

    url = str(request.url)
    if "releases" in url:
        return Resp(RELEASES)
    if "/issues/" in url:
        return Resp(ISSUE)
    if "community.json" in url:
        return Resp(PORTWATCH)
    return Resp({"ok": True})


@pytest.mark.asyncio
async def test_fetch_compose_and_dry_run(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_http_send(monkeypatch, _fake_send)
    data = await fetch_runner_watch_data(window_hours=36)
    assert isinstance(data, WatchData)
    assert data.releases and data.releases[0].tag == "v1.1.7"
    assert data.releases[0].cache_label == "FULL"
    assert "pipeline" in data.releases[0].matched_keywords
    assert data.issues[0].number == "537" and data.issues[0].state == "open"
    assert data.portwatch_ok and data.metrics[0].runner_id == "larp"
    assert data.metrics[0].crashes_per_hour == pytest.approx(1.42)

    report = compose_report(data)
    assert "v1.1.7" in report and "#537" in report and "1.42" in report


@pytest.mark.asyncio
async def test_dry_run_input_defaults() -> None:
    payload = RunnerWatchInput(chat_id="123")
    assert payload.dry_run is False and payload.window_hours == 36


@pytest.mark.asyncio
async def test_send_skipped_without_token(monkeypatch: pytest.MonkeyPatch) -> None:
    from worker.workflows.runner_watch import send_telegram_message

    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    result = await send_telegram_message(chat_id="123", text="hi")
    assert result.sent is False and "TELEGRAM_BOT_TOKEN" in result.detail


def test_report_without_data() -> None:
    report = compose_report(WatchData())
    assert "portwatch недоступен" in report
