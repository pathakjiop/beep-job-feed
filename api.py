"""REST API for the job feed. Run with: uvicorn api:app"""

import json
import os
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from jobfeed import feed
from jobfeed.ratelimit import RateLimiter
from jobfeed.search import paginate, search_jobs

app = FastAPI(title="Job Feed API")
DATA_PATH = Path(__file__).resolve().parent / "data" / "jobs.json"
limiter = RateLimiter(limit=int(os.getenv("RATE_LIMIT_PER_MINUTE", "120")))


def error(status, code, message, **extra):
    return JSONResponse({"error": code, "message": message, **extra}, status_code=status)


def load_jobs():
    try:
        return feed.load(DATA_PATH)
    except (OSError, json.JSONDecodeError):
        raise HTTPException(503, "Job data is unavailable")


def rate_limit(request: Request):
    # Behind a proxy (Render) the client IP is in X-Forwarded-For.
    forwarded = request.headers.get("x-forwarded-for", "")
    key = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
    wait = limiter.check(key)
    if wait:
        raise HTTPException(429, "Too many requests", headers={"Retry-After": str(wait)})


@app.get("/jobs", dependencies=[Depends(rate_limit)])
async def get_jobs(
    response: Response,
    q: str = "",
    city: str | None = None,
    experience: str | None = None,
    company: str | None = None,
    sort: Literal["date", "company", "relevance"] = "date",
    page: int | None = Query(None, ge=1),
    page_size: int | None = Query(None, ge=1, le=100),
    fresher_only: bool = True,
):
    """Fresher jobs as a plain list, newest first. Example: /jobs?city=Pune&q=analyst

    Paging is opt-in: pass page and/or page_size. Totals are in the X-* headers.
    """
    results = search_jobs(load_jobs(), query=q, city=city, experience=experience,
                          company=company, sort=sort, fresher_only=fresher_only)
    response.headers["X-Total-Count"] = str(len(results))
    if page is None and page_size is None:
        return results
    results, meta = paginate(results, page or 1, page_size or 20)
    response.headers.update({"X-Page": str(meta["page"]), "X-Page-Size": str(meta["page_size"]),
                             "X-Total-Pages": str(meta["total_pages"])})
    return results


@app.get("/health")
async def health():
    """Liveness check for the host (not rate limited)."""
    try:
        count = len(load_jobs())
    except HTTPException:
        return error(503, "unhealthy", "Job data is unavailable")
    return {"status": "ok", "jobs": count}


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    details = [{"field": ".".join(str(p) for p in e["loc"][1:]), "problem": e["msg"]}
               for e in exc.errors()]
    return error(422, "invalid_request", "Check the query parameters", details=details)


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    codes = {404: "not_found", 405: "method_not_allowed", 429: "rate_limited", 503: "unavailable"}
    return JSONResponse({"error": codes.get(exc.status_code, "error"), "message": str(exc.detail)},
                        status_code=exc.status_code, headers=exc.headers)


@app.exception_handler(Exception)
async def unexpected_error(request, exc):
    return error(500, "internal_error", "Something went wrong on our side")
