# job-feed-starter (practice repo for a hiring task)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed.
Run the tests: `pip install pytest && pytest -q`. Three tests fail today. See `ISSUE.md`.

## Run
```bash
python -m pip install -r requirements.txt
python -m uvicorn api:app --port 8000
```

## GET /jobs
Always returns a JSON list. Examples:
```bash
curl "localhost:8000/jobs?city=Pune&q=analyst"
curl "localhost:8000/jobs?q=analist&sort=relevance"              # typo tolerant
curl "localhost:8000/jobs?city=Bangalore&company=acme&experience=0"
curl -i "localhost:8000/jobs?page=2&page_size=10"                # totals in X-* headers
```
| param | meaning |
|---|---|
| `q` | title search. Exact substring first; typos are tolerated only if nothing matches exactly. Empty = all jobs |
| `city` | alias and case insensitive (bangalore = Bengaluru) |
| `experience` | number = accepts at most N years; text (e.g. `fresher`) matches the label |
| `company` | company name contains this text |
| `sort` | `date` (default, newest first), `company`, `relevance` |
| `page`, `page_size` | opt-in paging (page_size 1-100, default 20). Headers: `X-Total-Count`, `X-Page`, `X-Page-Size`, `X-Total-Pages` |
| `fresher_only` | default true; use `false` to include experienced roles |

Same core logic as `jobfeed.feed.search(jobs, city=None, role_contains=None, fresher_only=True)`.

## GET /health
`{"status":"ok","jobs":325}`, or 503 if the data file is unreadable. Not rate limited, so a host can ping it.

## Errors
All errors are JSON: `{"error": "<code>", "message": "..."}`.
422 `invalid_request` (with `details`), 429 `rate_limited` (with `Retry-After`), 503 `unavailable`, 500 `internal_error`.

## Rate limiting
Per client IP, in memory, default 120 requests/minute (`RATE_LIMIT_PER_MINUTE` env var).

## Tests
```bash
python -m pytest -q
```
