"""Load, clean, and search the job feed."""

import json
import re


CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}


def load(path="data/jobs.json"):
    with open(path) as f:
        return json.load(f)

def normalize_city(city):
    c = city.strip().lower()
    return CITY_ALIASES.get(c, c.title())

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = experience.lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return int(nums[0]) if nums else None

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1

def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city)."""
    seen, out = set(), []
    for j in jobs:
        k = (" ".join(j["company"].split()).casefold(),
            " ".join(j["title"].split()).casefold(),
            normalize_city(j["city"]).casefold()
        )
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out

def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Return matching jobs, newest first, with normalized cities."""
    if fresher_only:
        cleaned = fresher_feed(jobs)
    else:
        cleaned = [dict(job, city=normalize_city(job["city"])) for job in dedupe(jobs)]

    city = normalize_city(city) if city and city.strip() else None
    role = role_contains.strip().casefold() if role_contains else None
    matches = (
        job for job in cleaned
        if (not city or job["city"].casefold() == city.casefold())
        and (not role or role in job["title"].casefold())
    )
    by_id = sorted(matches, key=lambda job: job.get("id", ""))
    return sorted(by_id, key=lambda job: job.get("posted_on", ""), reverse=True)
