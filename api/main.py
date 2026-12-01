"""Güvenlik Gözlemevi FastAPI servisi."""

from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager
from typing import Any
from xml.sax.saxutils import escape

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from engine import ScanError, normalize_domain, scan_domain

from . import store
from .security import client_ip, limiter, report_limiter

SCAN_CONCURRENCY = int(os.getenv("SCAN_CONCURRENCY", "3"))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.init_db()
    app.state.scan_semaphore = asyncio.Semaphore(SCAN_CONCURRENCY)
    yield


app = FastAPI(
    title="Güvenlik Gözlemevi API",
    description=(
        "Pasif alan adı güvenlik denetimi: SPF, DMARC, CAA, DNSSEC, TLS, "
        "HTTP güvenlik başlıkları ve Certificate Transparency."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    if request.url.path.startswith("/api/badge"):
        # Rozet doğrudan tarayıcıda açılsa bile script çalıştırmasın.
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'unsafe-inline'; sandbox"
        )
        response.headers["Cross-Origin-Resource-Policy"] = "cross-origin"
    return response


@app.get("/")
async def root() -> dict[str, Any]:
    return {
        "name": "Güvenlik Gözlemevi API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": ["/api/scan", "/api/report/{domain}", "/api/stats", "/api/badge/{domain}.svg"],
    }


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


async def _run_scan(normalized: str) -> dict[str, Any]:
    semaphore: asyncio.Semaphore = app.state.scan_semaphore
    async with semaphore:
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(scan_domain, normalized), timeout=90
            )
        except ScanError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except asyncio.TimeoutError as exc:
            raise HTTPException(
                status_code=504, detail="Tarama zaman aşımına uğradı, lütfen tekrar deneyin."
            ) from exc
        except Exception as exc:  # pragma: no cover - beklenmeyen altyapı hatası
            raise HTTPException(
                status_code=502,
                detail="Tarama sırasında beklenmeyen bir hata oluştu.",
            ) from exc
    await asyncio.to_thread(store.save_scan, result)
    result["cached"] = False
    return result


@app.get("/api/scan")
async def scan(domain: str, request: Request, refresh: bool = False) -> dict[str, Any]:
    """Alan adını tarar; 24 saatlik önbellek varsa doğrudan döndürür."""
    try:
        normalized = normalize_domain(domain)
    except ScanError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not refresh:
        cached = await asyncio.to_thread(store.get_cached, normalized)
        if cached is not None:
            return cached

    allowed, retry_after = limiter.check(client_ip(request))
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=(
                "Çok fazla tarama isteği gönderdiniz. "
                f"Lütfen {retry_after} saniye sonra tekrar deneyin."
            ),
            headers={"Retry-After": str(retry_after)},
        )

    return await _run_scan(normalized)


@app.get("/api/report/{domain}")
async def report(domain: str, request: Request) -> dict[str, Any]:
    """Rapor sayfası için: taze önbellek yoksa taramayı yeniler."""
    try:
        normalized = normalize_domain(domain)
    except ScanError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    cached = await asyncio.to_thread(store.get_cached, normalized)
    if cached is not None:
        return cached

    allowed, retry_after = report_limiter.check(client_ip(request))
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=(
                "Bu adresten çok fazla rapor isteği geldi. "
                f"Lütfen {retry_after} saniye sonra tekrar deneyin."
            ),
            headers={"Retry-After": str(retry_after)},
        )

    try:
        return await _run_scan(normalized)
    except HTTPException:
        stale = await asyncio.to_thread(store.get_latest, normalized)
        if stale is not None:
            stale["cached"] = True
            stale["stale"] = True
            return stale
        raise


@app.get("/api/stats")
async def stats(response: Response) -> dict[str, Any]:
    response.headers["Cache-Control"] = "public, max-age=60"
    return await asyncio.to_thread(store.stats)


_GRADE_COLORS = {
    "A+": "#10b981",
    "A": "#22c55e",
    "B": "#84cc16",
    "C": "#eab308",
    "D": "#f97316",
    "F": "#ef4444",
}


def _badge_svg(domain: str, result: dict[str, Any] | None) -> str:
    if result is None:
        grade, score, color = "?", "", "#64748b"
        right = "taranmadı"
    else:
        grade = str(result.get("grade", "?"))
        if grade not in _GRADE_COLORS:
            grade = "?"
        color = _GRADE_COLORS.get(grade, "#64748b")
        try:
            score = f" · {int(result.get('score', 0))}"
        except (TypeError, ValueError):
            score = ""
        right = f"Güvenlik: {grade}{score}"
    right = escape(right)
    left = "guvenlikgozlemevi"
    left_width = 130
    right_width = 20 + len(right) * 7
    width = left_width + right_width
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="28" role="img" aria-label="{left}: {right}">
  <title>{left}: {right}</title>
  <linearGradient id="s" x2="0" y2="100%">
    <stop offset="0" stop-color="#bbb" stop-opacity=".1"/>
    <stop offset="1" stop-opacity=".1"/>
  </linearGradient>
  <clipPath id="r"><rect width="{width}" height="28" rx="4" fill="#fff"/></clipPath>
  <g clip-path="url(#r)">
    <rect width="{left_width}" height="28" fill="#0f172a"/>
    <rect x="{left_width}" width="{right_width}" height="28" fill="{color}"/>
    <rect width="{width}" height="28" fill="url(#s)"/>
  </g>
  <g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">
    <text x="{left_width / 2}" y="18" fill="#0b1220" opacity=".3">{left}</text>
    <text x="{left_width / 2}" y="17">{left}</text>
    <text x="{left_width + right_width / 2}" y="18" fill="#0b1220" opacity=".3">{right}</text>
    <text x="{left_width + right_width / 2}" y="17">{right}</text>
  </g>
</svg>"""


@app.get("/api/badge/{domain}")
async def badge(domain: str) -> Response:
    """Önbellekteki son sonuçtan dinamik SVG rozet üretir (tarama tetiklemez)."""
    cleaned = domain[:-4] if domain.lower().endswith(".svg") else domain
    try:
        normalized = normalize_domain(cleaned)
    except ScanError:
        normalized = cleaned[:100]
        result = None
    else:
        result = await asyncio.to_thread(store.get_latest, normalized)
    svg = _badge_svg(normalized, result)
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=300"},
    )
