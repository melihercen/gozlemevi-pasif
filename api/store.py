"""SQLite tabanlı tarama geçmişi ve anonim istatistik deposu."""

from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent.parent
try:  # .env varsa yükle (opsiyonel bağımlılık)
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:  # pragma: no cover
    pass

DB_PATH = Path(os.getenv("DB_PATH", ROOT / "data" / "observatory.db"))
CACHE_HOURS = int(os.getenv("CACHE_HOURS", "24"))
STATS_TTL_SECONDS = int(os.getenv("STATS_CACHE_SECONDS", "60"))

_stats_cache: dict[str, Any] | None = None
_stats_cached_at = 0.0
_stats_lock = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    domain      TEXT    NOT NULL,
    scanned_at  TEXT    NOT NULL,
    score       INTEGER NOT NULL,
    grade       TEXT    NOT NULL,
    result_json TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_scans_domain_time ON scans(domain, scanned_at DESC);
CREATE INDEX IF NOT EXISTS idx_scans_time ON scans(scanned_at DESC);
"""


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10.0)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=NORMAL")
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db() -> None:
    with _connect() as connection:
        connection.executescript(_SCHEMA)


def save_scan(result: dict[str, Any]) -> None:
    with _connect() as connection:
        connection.execute(
            "INSERT INTO scans (domain, scanned_at, score, grade, result_json) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                result["domain"],
                result["scanned_at"],
                int(result["score"]),
                result["grade"],
                json.dumps(result, ensure_ascii=False, separators=(",", ":")),
            ),
        )
        # 180 günden eski geçmişi temizle (istatistikler güncel kalır).
        cutoff = (
            dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=180)
        ).isoformat(timespec="seconds")
        connection.execute("DELETE FROM scans WHERE scanned_at < ?", (cutoff,))
    global _stats_cached_at
    _stats_cached_at = 0.0


def get_latest(domain: str) -> dict[str, Any] | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT result_json, scanned_at FROM scans "
            "WHERE domain = ? ORDER BY scanned_at DESC LIMIT 1",
            (domain,),
        ).fetchone()
    if row is None:
        return None
    return json.loads(row["result_json"])


def get_cached(domain: str, max_age_hours: int | None = None) -> dict[str, Any] | None:
    age_limit = CACHE_HOURS if max_age_hours is None else max_age_hours
    result = get_latest(domain)
    if result is None:
        return None
    try:
        scanned_at = dt.datetime.fromisoformat(result["scanned_at"])
    except (KeyError, ValueError):
        return None
    if scanned_at.tzinfo is None:
        scanned_at = scanned_at.replace(tzinfo=dt.timezone.utc)
    age = dt.datetime.now(dt.timezone.utc) - scanned_at
    if age > dt.timedelta(hours=age_limit):
        return None
    result["cached"] = True
    result["cache_age_seconds"] = int(age.total_seconds())
    return result


def _latest_results() -> list[dict[str, Any]]:
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT result_json, scanned_at FROM (
                SELECT result_json, scanned_at, domain,
                       ROW_NUMBER() OVER (
                           PARTITION BY domain ORDER BY scanned_at DESC
                       ) AS rn
                FROM scans
            ) WHERE rn = 1
            ORDER BY scanned_at DESC
            """
        ).fetchall()
    results: list[dict[str, Any]] = []
    for row in rows:
        try:
            results.append(json.loads(row["result_json"]))
        except json.JSONDecodeError:  # pragma: no cover
            continue
    return results


def _pct(part: int, whole: int) -> int:
    return int(round(part / whole * 100)) if whole else 0


def _status_of(result: dict[str, Any], check_id: str) -> str:
    for check in result.get("checks", []):
        if check.get("id") == check_id:
            return str(check.get("status", "fail"))
    return "fail"


def _remember_stats(payload: dict[str, Any]) -> dict[str, Any]:
    global _stats_cache, _stats_cached_at
    with _stats_lock:
        _stats_cache = payload
        _stats_cached_at = time.monotonic()
    return payload


def stats() -> dict[str, Any]:
    global _stats_cache
    with _stats_lock:
        if (
            _stats_cache is not None
            and time.monotonic() - _stats_cached_at < STATS_TTL_SECONDS
        ):
            return _stats_cache

    results = _latest_results()
    total = len(results)
    total_scans = 0
    with _connect() as connection:
        total_scans = connection.execute("SELECT COUNT(*) AS c FROM scans").fetchone()["c"]

    if not total:
        return _remember_stats(
            {
                "total_domains": 0,
                "total_scans": total_scans,
                "average_score": 0,
                "dmarc_missing_pct": 0,
                "spf_missing_pct": 0,
                "csp_missing_pct": 0,
                "hsts_missing_pct": 0,
                "dnssec_missing_pct": 0,
                "security_txt_missing_pct": 0,
                "testing_exposed_pct": 0,
                "grade_distribution": [
                    {"grade": g, "count": 0, "pct": 0}
                    for g in ("A+", "A", "B", "C", "D", "F")
                ],
                "top_missing": [],
                "category_averages": [],
                "recent": [],
                "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(
                    timespec="seconds"
                ),
            }
        )

    average = round(sum(int(r.get("score", 0)) for r in results) / total, 1)
    grade_order = ("A+", "A", "B", "C", "D", "F")
    grade_counts = {grade: 0 for grade in grade_order}
    for result in results:
        grade = result.get("grade", "F")
        if grade in grade_counts:
            grade_counts[grade] += 1

    missing_counts: dict[str, dict[str, Any]] = {}
    for result in results:
        for check in result.get("checks", []):
            if check.get("status") == "fail":
                entry = missing_counts.setdefault(
                    check["id"],
                    {"id": check["id"], "title": check["title"], "count": 0},
                )
                entry["count"] += 1

    top_missing = sorted(
        (
            {**entry, "pct": _pct(entry["count"], total)}
            for entry in missing_counts.values()
        ),
        key=lambda item: item["count"],
        reverse=True,
    )[:6]

    def failing(check_id: str) -> int:
        return sum(
            1
            for result in results
            if _status_of(result, check_id) in {"fail", "warn"}
        )

    category_totals: dict[str, dict[str, float]] = {}
    for result in results:
        for category in result.get("categories", []):
            entry = category_totals.setdefault(
                category["key"], {"score": 0.0, "max": float(category["max_points"])}
            )
            entry["score"] += float(category.get("score", 0))
    category_averages = [
        {
            "key": key,
            "score": round(value["score"] / total, 1),
            "max_points": int(value["max"]),
            "pct": _pct(round(value["score"] / total), int(value["max"])),
        }
        for key, value in category_totals.items()
    ]

    recent = [
        {
            "domain": result.get("domain"),
            "score": result.get("score"),
            "grade": result.get("grade"),
            "scanned_at": result.get("scanned_at"),
        }
        for result in results[:8]
    ]

    return _remember_stats(
        {
        "total_domains": total,
        "total_scans": total_scans,
        "average_score": average,
        "dmarc_missing_pct": _pct(failing("dmarc"), total),
        "spf_missing_pct": _pct(
            sum(1 for r in results if _status_of(r, "spf") == "fail"), total
        ),
        "csp_missing_pct": _pct(
            sum(1 for r in results if _status_of(r, "csp") == "fail"), total
        ),
        "hsts_missing_pct": _pct(
            sum(1 for r in results if _status_of(r, "hsts") == "fail"), total
        ),
        "dnssec_missing_pct": _pct(
            sum(1 for r in results if _status_of(r, "dnssec") == "fail"), total
        ),
        "security_txt_missing_pct": _pct(
            sum(1 for r in results if _status_of(r, "security_txt") == "fail"), total
        ),
        "testing_exposed_pct": _pct(
            sum(
                1
                for r in results
                if _status_of(r, "ct_subdomains") in {"fail", "warn"}
            ),
            total,
        ),
        "grade_distribution": [
            {
                "grade": grade,
                "count": grade_counts[grade],
                "pct": _pct(grade_counts[grade], total),
            }
            for grade in grade_order
        ],
        "top_missing": top_missing,
        "category_averages": category_averages,
        "recent": recent,
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        }
    )
