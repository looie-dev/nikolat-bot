"""USD High-Impact economic calendar filter using FairEconomy/ForexFactory feed."""

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple
import urllib.error
import urllib.request

from state_store import load_json_state, save_json_state

logger = logging.getLogger(__name__)

NEWS_FEED_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
DEFAULT_REFRESH_SECONDS = 21600  # 6 hours (weekly feed changes rarely; avoids 429)
DEFAULT_RETRY_BACKOFF_WITH_CACHE_SECONDS = 3600
DEFAULT_RETRY_BACKOFF_EMPTY_SECONDS = 600
MAX_CACHED_EVENT_AGE_SECONDS = 8 * 86400


@dataclass(frozen=True)
class NewsEvent:
    title: str
    country: str
    impact: str
    timestamp_sec: int


class NewsFilter:
    """Fetches and caches USD High-Impact events to block entries around news spikes."""

    def __init__(
        self,
        buffer_minutes: int = 15,
        refresh_seconds: int = DEFAULT_REFRESH_SECONDS,
        feed_url: str = NEWS_FEED_URL,
        cache_path: Optional[Path] = None,
        remote_key: str = "",
    ):
        self.buffer_minutes = buffer_minutes
        self.refresh_seconds = refresh_seconds
        self.feed_url = feed_url
        self.cache_path = cache_path
        self.remote_key = remote_key
        self._events: List[NewsEvent] = []
        self._last_fetch: float = 0.0
        self._next_retry_at: float = 0.0
        self._frozen_for_test: bool = False
        self._load_cached_events()

    def _serialize_events(self, events: List[NewsEvent], fetched_at: int) -> Dict[str, Any]:
        return {
            "fetched_at": fetched_at,
            "events": [
                {
                    "title": ev.title,
                    "country": ev.country,
                    "impact": ev.impact,
                    "timestamp_sec": ev.timestamp_sec,
                }
                for ev in events
            ],
        }

    def _load_cached_events(self) -> None:
        if self.buffer_minutes <= 0 or not self.cache_path:
            return
        state = load_json_state(
            self.cache_path,
            default_factory=dict,
            remote_key=self.remote_key,
        )
        if not state:
            return
        now = time.time()
        min_ts = int(now - MAX_CACHED_EVENT_AGE_SECONDS)
        loaded: List[NewsEvent] = []
        for raw in state.get("events") or []:
            try:
                ts = int(raw["timestamp_sec"])
                if ts < min_ts:
                    continue
                loaded.append(
                    NewsEvent(
                        title=str(raw.get("title", "USD High Impact")),
                        country=str(raw.get("country", "USD")),
                        impact=str(raw.get("impact", "High")),
                        timestamp_sec=ts,
                    )
                )
            except Exception:
                continue
        if loaded:
            self._events = loaded
        fetched_at = float(state.get("fetched_at") or 0.0)
        if 0.0 < fetched_at <= now:
            self._last_fetch = fetched_at

    def _save_cached_events(self, events: List[NewsEvent], fetched_at: int) -> None:
        if not self.cache_path:
            return
        try:
            save_json_state(
                self.cache_path,
                self._serialize_events(events, fetched_at),
                remote_key=self.remote_key,
            )
        except Exception as exc:
            logger.warning("Failed to save cached economic calendar: %s", exc)

    @staticmethod
    def _parse_retry_after(exc: BaseException) -> Optional[int]:
        if isinstance(exc, urllib.error.HTTPError) and exc.headers:
            raw = exc.headers.get("Retry-After")
            if raw and str(raw).strip().isdigit():
                return int(str(raw).strip())
        return None

    def refresh(self, force: bool = False) -> None:
        if self.buffer_minutes <= 0 or self._frozen_for_test:
            return
        now = time.time()
        if not force:
            if now < self._next_retry_at:
                return
            if self._last_fetch > 0 and (now - self._last_fetch) < self.refresh_seconds:
                return
        try:
            req = urllib.request.Request(
                self.feed_url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                    ),
                    "Accept": "application/json,text/plain,*/*",
                },
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            parsed: List[NewsEvent] = []
            for item in raw:
                if item.get("country") != "USD" or item.get("impact") != "High":
                    continue
                date_str = item.get("date")
                if not date_str:
                    continue
                dt = datetime.fromisoformat(date_str)
                ts = int(dt.astimezone(timezone.utc).timestamp())
                parsed.append(
                    NewsEvent(
                        title=str(item.get("title", "USD High Impact")),
                        country="USD",
                        impact="High",
                        timestamp_sec=ts,
                    )
                )
            self._events = parsed
            self._last_fetch = now
            self._next_retry_at = 0.0
            self._save_cached_events(parsed, int(now))
            logger.info("Loaded %d USD High-Impact news events", len(parsed))
        except Exception as exc:
            # Preserve any previously loaded/cached events and back off cleanly on 429/errors.
            default_backoff = (
                DEFAULT_RETRY_BACKOFF_WITH_CACHE_SECONDS
                if self._events
                else DEFAULT_RETRY_BACKOFF_EMPTY_SECONDS
            )
            retry_after = self._parse_retry_after(exc)
            backoff = max(default_backoff, min(4 * 3600, retry_after)) if retry_after else default_backoff
            self._next_retry_at = now + backoff
            logger.warning(
                "Failed to fetch economic calendar (%s); keeping %d cached events, retry in %ds",
                exc,
                len(self._events),
                backoff,
            )

    def check_blocked(self, now_sec: Optional[int] = None) -> Tuple[bool, Optional[NewsEvent]]:
        """Return (True, event) if now_sec falls within +/- buffer_minutes of a USD High event."""
        if self.buffer_minutes <= 0:
            return False, None
        self.refresh()
        ts = int(now_sec if now_sec is not None else time.time())
        window = self.buffer_minutes * 60
        for ev in self._events:
            if abs(ts - ev.timestamp_sec) <= window:
                return True, ev
        return False, None

    def upcoming_events(self, hours: int = 24, now_sec: Optional[int] = None) -> List[NewsEvent]:
        self.refresh()
        ts = int(now_sec if now_sec is not None else time.time())
        end = ts + hours * 3600
        return sorted(
            [ev for ev in self._events if ts <= ev.timestamp_sec <= end],
            key=lambda e: e.timestamp_sec,
        )

    def set_events_for_test(self, events: List[NewsEvent]) -> None:
        self._events = events
        self._last_fetch = time.time()
        self._frozen_for_test = True
