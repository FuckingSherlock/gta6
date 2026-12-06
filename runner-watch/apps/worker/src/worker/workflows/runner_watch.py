"""Twice-daily GTA VI runner watch: releases, tracked issues, portwatch stability metrics."""

from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import BaseModel, Field

from mistralai.workflows import activity, workflow

GITHUB_API = "https://api.github.com"
LARP_REPO = "gamingwithhomie/larp"
LARP_RELEASES_URL = f"{GITHUB_API}/repos/{LARP_REPO}/releases?per_page=15"
PORTWATCH_URL = "https://portwatch-vi.xyz/data/community.json"
PORTWATCH_MIRROR_URL = "https://raw.githubusercontent.com/4lwayz/portwatch-vi/main/data/community.json"
TELEGRAM_API = "https://api.telegram.org"

WATCHED_ISSUES: dict[str, str] = {
    "537": "фризы в мире с GPU 0% (warm-start regression)",
    "622": "texture-upload backpressure (попин текстур)",
    "653": "попин текстур на RTX 5070",
    "335": "drop шейдеров BRDF/LUT при LARP_PIPELINE_WAIT_MS>0",
    "340": "flat water",
}

STABILITY_KEYWORDS = (
    "warm",
    "hitch",
    "freeze",
    "frozen",
    "stutter",
    "pipeline",
    "texture",
    "backpressure",
    "pop-in",
    "popin",
    "stability",
    "crash",
    "memory",
    "disk",
    "stream",
)
CACHE_LABELS = ("NONE", "PARTIAL", "FULL")


class RunnerWatchInput(BaseModel):
    chat_id: str
    dry_run: bool = False
    window_hours: int = 36


class ReleaseInfo(BaseModel):
    tag: str
    name: str
    url: str
    published_at: datetime | None = None
    is_recent: bool = False
    cache_label: str | None = None
    matched_keywords: list[str] = Field(default_factory=list)
    notes_excerpt: str = ""


class IssueInfo(BaseModel):
    number: str
    title: str
    state: str
    comments: int = 0
    updated_at: datetime | None = None
    url: str
    closed_recently: bool = False


class RunnerMetrics(BaseModel):
    runner_id: str
    score: float | None = None
    nvidia_fps: float | None = None
    nvidia_reports: int | None = None
    crashes_per_hour: float | None = None
    ram_gb: float | None = None
    water: float | None = None
    off_fps: float | None = None
    raw_snippet: str = ""


class WatchData(BaseModel):
    releases: list[ReleaseInfo] = Field(default_factory=list)
    issues: list[IssueInfo] = Field(default_factory=list)
    metrics: list[RunnerMetrics] = Field(default_factory=list)
    portwatch_ok: bool = False


class TelegramResult(BaseModel):
    sent: bool
    detail: str = ""


class RunnerWatchOutput(BaseModel):
    report: str
    telegram: TelegramResult


def _match_keywords(text: str) -> list[str]:
    lowered = text.lower()
    return [kw for kw in STABILITY_KEYWORDS if kw in lowered]


def _cache_label(body: str) -> str | None:
    upper = body.upper()
    for label in CACHE_LABELS:
        if label in upper:
            return label
    return None


def _parse_dt(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


@activity()
async def fetch_runner_watch_data(window_hours: int) -> WatchData:
    import httpx

    now = datetime.now(timezone.utc)
    window = timedelta(hours=window_hours)
    data = WatchData()

    headers = {"Accept": "application/vnd.github+json", "User-Agent": "runner-watch"}
    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.get(LARP_RELEASES_URL, headers=headers)
            resp.raise_for_status()
            for rel in resp.json():
                published = _parse_dt(rel.get("published_at"))
                body = rel.get("body") or ""
                data.releases.append(
                    ReleaseInfo(
                        tag=rel.get("tag_name") or "?",
                        name=rel.get("name") or rel.get("tag_name") or "?",
                        url=rel.get("html_url") or "",
                        published_at=published,
                        is_recent=published is not None and now - published <= window,
                        cache_label=_cache_label(body),
                        matched_keywords=_match_keywords(f"{rel.get('name') or ''}\n{body}"),
                        notes_excerpt=" ".join(body.split())[:200],
                    )
                )
        except httpx.HTTPError:
            pass

        for number, _ in WATCHED_ISSUES.items():
            try:
                resp = await client.get(f"{GITHUB_API}/repos/{LARP_REPO}/issues/{number}", headers=headers)
                resp.raise_for_status()
                issue = resp.json()
                updated = _parse_dt(issue.get("updated_at"))
                state_reason = issue.get("state_reason")
                data.issues.append(
                    IssueInfo(
                        number=number,
                        title=issue.get("title") or "",
                        state=issue.get("state") or "unknown",
                        comments=issue.get("comments") or 0,
                        updated_at=updated,
                        url=issue.get("html_url") or "",
                        closed_recently=issue.get("state") == "closed"
                        and state_reason == "completed"
                        and updated is not None
                        and now - updated <= window,
                    )
                )
            except httpx.HTTPError:
                data.issues.append(
                    IssueInfo(number=number, title=WATCHED_ISSUES[number], state="fetch_failed", url="")
                )

    portwatch: dict[str, Any] | None = None
    async with httpx.AsyncClient(timeout=30) as client:
        for url in (PORTWATCH_URL, PORTWATCH_MIRROR_URL):
            try:
                resp = await client.get(url)
                resp.raise_for_status()
                portwatch = resp.json()
                break
            except (httpx.HTTPError, ValueError):
                continue
    if portwatch is not None:
        data.portwatch_ok = True
        builds = portwatch.get("builds") or {}
        if isinstance(builds, list):
            builds = {str(b.get("id", i)): b for i, b in enumerate(builds) if isinstance(b, dict)}
        for key, build in builds.items():
            if not isinstance(build, dict):
                continue
            label = str(key).lower()
            if not ("larp" in label or "cnf" in label or "darner" in label):
                continue

            def num(source: Any, *path: str) -> float | None:
                node: Any = source
                for part in path:
                    if not isinstance(node, dict):
                        return None
                    node = node.get(part)
                if isinstance(node, (int, float)):
                    return float(node)
                return None

            metrics = RunnerMetrics(
                runner_id=str(key),
                score=num(build, "lab", "score") or num(build, "score"),
                nvidia_fps=num(build, "byVendor", "NVIDIA", "fps"),
                nvidia_reports=(
                    float(v)
                    if isinstance(v := num(build, "byVendor", "NVIDIA", "reports"), float)
                    else None
                ),
                crashes_per_hour=num(build, "crashesPerHour"),
                ram_gb=num(build, "gta", "ramGb"),
                water=num(build, "features", "water"),
                off_fps=num(build, "modes", "off", "fps"),
                raw_snippet=str(build)[:300],
            )
            if metrics.nvidia_reports is not None:
                metrics.nvidia_reports = int(metrics.nvidia_reports)
            data.metrics.append(metrics)

    return data


@activity(retry_policy_max_attempts=1)
async def send_telegram_message(chat_id: str, text: str) -> TelegramResult:
    import os

    import httpx

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return TelegramResult(sent=False, detail="TELEGRAM_BOT_TOKEN is not set")
    url = f"{TELEGRAM_API}/bot{token}/sendMessage"

    chunks: list[str] = []
    current = ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > 3900:
            chunks.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current:
        chunks.append(current)

    async with httpx.AsyncClient(timeout=30) as client:
        for chunk in chunks:
            payload = {
                "chat_id": chat_id,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }
            try:
                resp = await client.post(url, json=payload)
                body = resp.json()
            except (httpx.HTTPError, ValueError) as exc:
                return TelegramResult(sent=False, detail=f"telegram request failed: {exc}")
            if resp.status_code != 200 or not body.get("ok"):
                return TelegramResult(
                    sent=False, detail=f"telegram error {resp.status_code}: {str(body)[:200]}"
                )
    return TelegramResult(sent=True, detail=f"delivered in {len(chunks)} message(s)")


def compose_report(data: WatchData) -> str:
    lines: list[str] = ["<b>GTA VI runners — дайджест обновлений</b>", ""]

    recent = [r for r in data.releases if r.is_recent][:6]
    lines.append(f"<b>larp ({LARP_REPO})</b>")
    if recent:
        for rel in recent:
            when = rel.published_at.strftime("%d.%m %H:%M") if rel.published_at else "?"
            lines.append(f"🆕 <b>{rel.tag}</b> ({when}) — {rel.url}")
            if rel.cache_label:
                lines.append(f"   кэш-лейбл: {rel.cache_label}")
            if rel.matched_keywords:
                lines.append(f"   🔎 по теме стабильности/диска: {', '.join(rel.matched_keywords[:6])}")
            if rel.notes_excerpt:
                lines.append(f"   {rel.notes_excerpt}")
        skipped = sum(1 for r in data.releases if r.is_recent) - len(recent)
        if skipped > 0:
            lines.append(f"   …и ещё {skipped} релизов за окно (все: {LARP_RELEASES_URL})")
    else:
        latest = data.releases[0] if data.releases else None
        if latest:
            when = latest.published_at.strftime("%d.%m %H:%M") if latest.published_at else "?"
            lines.append(f"новых релизов нет; последний — {latest.tag} ({when})")
        else:
            lines.append("не удалось получить список релизов")

    lines.append("")
    lines.append("<b>Отслеживаемые issues</b>")
    for issue in data.issues:
        topic = WATCHED_ISSUES.get(issue.number, "")
        if issue.state == "closed":
            flag = "✅ закрыт"
        elif issue.state == "fetch_failed":
            flag = "⚠️ не получен"
        else:
            flag = "🔴 открыт"
        suffix = " — недавно закрыт!" if issue.closed_recently else ""
        lines.append(f"{flag} <a href=\"{issue.url}\">#{issue.number}</a> {topic} (коммент.: {issue.comments}){suffix}")

    lines.append("")
    lines.append("<b>Portwatch (стабильность)</b>")
    if not data.portwatch_ok:
        lines.append("⚠️ portwatch недоступен (обе точки)")
    elif not data.metrics:
        lines.append("larp/darner в выборке не найдены")
    else:
        for m in data.metrics:
            parts = [f"<b>{m.runner_id}</b>"]
            if m.score is not None:
                parts.append(f"score {m.score:g}")
            if m.nvidia_fps is not None:
                parts.append(f"NVIDIA {m.nvidia_fps:g} fps")
            if m.nvidia_reports is not None:
                parts.append(f"({m.nvidia_reports} реп.)")
            if m.crashes_per_hour is not None:
                parts.append(f"крашей {m.crashes_per_hour:g}/ч")
            if m.ram_gb is not None:
                parts.append(f"RAM {m.ram_gb:g} ГБ")
            lines.append(" — ".join(parts))

    lines.append("")
    lines.append("Фокус: стабильность и задержки от выгрузки с диска (warm-start #537, texture-upload #622/#653).")
    return "\n".join(lines)


@workflow.define(name="runner-watch")
class RunnerWatchWorkflow:
    @workflow.entrypoint
    async def run(self, data: RunnerWatchInput) -> RunnerWatchOutput:
        watch = await fetch_runner_watch_data(window_hours=data.window_hours)
        report = compose_report(watch)
        if data.dry_run:
            telegram = TelegramResult(sent=False, detail="dry run: send skipped")
        else:
            telegram = await send_telegram_message(chat_id=data.chat_id, text=report)
        return RunnerWatchOutput(report=report, telegram=telegram)
