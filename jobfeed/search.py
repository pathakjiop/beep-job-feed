"""Filters, typo-tolerant matching, sorting and pagination.

Built on feed.search (clean, dedupe, city filter, newest first) and
feed.min_years, so nothing from feed.py is re-implemented here.
"""

import re
from difflib import SequenceMatcher
from math import ceil

from jobfeed import feed

SORTS = ("date", "company", "relevance")
FUZZY_CUTOFF = 0.75
MIN_FUZZY_LEN = 4   # shorter words must match exactly or as a substring
EXACT_FLOOR = 0.5   # score for an exact substring hit the word scorer misses


def words(text):
    return re.findall(r"[a-z0-9]+", str(text).casefold())


def term_score(term, candidates):
    """1.0 exact word, 0.9 substring, else typo similarity (0 if too weak)."""
    if term in candidates:
        return 1.0
    if any(term in word for word in candidates):
        return 0.9
    if len(term) < MIN_FUZZY_LEN:
        return 0.0
    best = max((SequenceMatcher(None, term, w).ratio() for w in candidates), default=0.0)
    return best if best >= FUZZY_CUTOFF else 0.0


def relevance(job, query):
    """Average term score (title counts double); 0 if any term has no match."""
    terms = words(query)
    if not terms:
        return 0.0
    title, other = words(job["title"]), words(f"{job['company']} {job['city']}")
    total = 0.0
    for term in terms:
        t, o = term_score(term, title), term_score(term, other)
        if max(t, o) == 0.0:
            return 0.0
        total += max(t * 2, o)
    return total / len(terms)


def matches_experience(job, experience):
    """A number means 'accepts at most N years'; text matches the label."""
    if not experience:
        return True
    value = experience.strip()
    if value.isdecimal():
        low = feed.min_years(job["experience"])
        return low is not None and low <= int(value)
    return value.casefold() in job["experience"].casefold()


def matches_company(job, company):
    return not company or company.strip().casefold() in job["company"].casefold()


def match_query(jobs, query):
    """[(job, score)] for the query. Exact title substring first; typo
    tolerance only kicks in when nothing matches exactly."""
    query = (query or "").strip()
    if not query:                                   # empty query: keep everything
        return [(job, 0.0) for job in jobs]
    exact = [j for j in jobs if query.casefold() in j["title"].casefold()]
    if exact:
        return [(j, relevance(j, query) or EXACT_FLOOR) for j in exact]
    fuzzy = [(j, relevance(j, query)) for j in jobs]
    return [(j, s) for j, s in fuzzy if s]


def sort_scored(scored, sort):
    """scored is already newest first; Python's sort is stable, so ties keep that."""
    if sort == "company":
        scored.sort(key=lambda item: item[0]["company"].casefold())
    elif sort == "relevance":
        scored.sort(key=lambda item: item[1], reverse=True)
    return scored


def paginate(items, page, page_size):
    start = (page - 1) * page_size
    meta = {"total": len(items), "page": page, "page_size": page_size,
            "total_pages": ceil(len(items) / page_size)}
    return items[start:start + page_size], meta


def search_jobs(jobs, query="", city=None, experience=None, company=None,
                sort="date", fresher_only=True):
    """All matching jobs, ordered. Raises ValueError for a bad sort."""
    if sort not in SORTS:
        raise ValueError("sort must be one of: " + ", ".join(SORTS))
    base = [j for j in feed.search(jobs, city=city, fresher_only=fresher_only)
            if matches_experience(j, experience) and matches_company(j, company)]
    scored = sort_scored(match_query(base, query), sort)
    return [job for job, _ in scored]
