import pytest

from jobfeed.search import paginate, search_jobs

SAMPLE_JOBS = [
    {"id": "1", "title": "Data Analyst", "company": "Alpha Corp", "city": "bangalore", "experience": "0-2 yrs", "posted_on": "2026-11-10"},
    {"id": "2", "title": "Backend Intern", "company": "Beta Labs", "city": "Pune", "experience": "Internship", "posted_on": "2026-11-20"},
    {"id": "3", "title": "Junior Analyst", "company": "DataWorks", "city": "Pune", "experience": "1-3 years", "posted_on": "2026-11-15"},
    {"id": "4", "title": "Senior Engineer", "company": "Zeta Tech", "city": "Pune", "experience": "3-5 years", "posted_on": "2026-11-25"},
]


def test_filters_by_city_company_and_fresher_only():
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS, city="Bangalore")] == ["1"]
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS, company="beta")] == ["2"]
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS, city="Pune", fresher_only=False)] == ["4", "2", "3"]


def test_filters_by_experience():
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS, experience="1")] == ["2", "3", "1"]
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS, experience="intern")] == ["2"]


def test_query_exact_and_fuzzy_match():
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS, query="analyst")] == ["3", "1"]
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS, query="analist")] == ["3", "1"]


def test_sorting_and_invalid_sort():
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS)] == ["2", "3", "1"]
    assert [j["id"] for j in search_jobs(SAMPLE_JOBS, sort="company")] == ["1", "2", "3"]
    relevance_jobs = [
        {"id": "a", "title": "DevOps", "company": "X", "city": "Pune", "experience": "Fresher", "posted_on": "2026-11-20"},
        {"id": "b", "title": "Web Dev", "company": "Y", "city": "Pune", "experience": "Fresher", "posted_on": "2026-11-10"},
    ]
    assert [j["id"] for j in search_jobs(relevance_jobs, query="dev", sort="relevance")] == ["b", "a"]
    with pytest.raises(ValueError):
        search_jobs(SAMPLE_JOBS, sort="salary")


def test_paginate():
    page_items, meta = paginate([1, 2, 3, 4, 5], page=2, page_size=2)
    assert page_items == [3, 4]
    assert meta == {"total": 5, "page": 2, "page_size": 2, "total_pages": 3}
