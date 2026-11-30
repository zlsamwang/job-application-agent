"""Unit tests for the shared filters and helpers in tools/joblists.py."""

import csv
import io
import json

import pytest
from joblists import (
    Filters,
    Job,
    applied_status,
    class_years_named,
    classify_track,
    clean_cell,
    filter_jobs,
    first_link,
    is_graduate_only,
    load_applied,
    location_matches,
    render,
)


def job(role="Software Intern", company="Example Corp", location="Chicago, IL", **kw):
    return Job(company=company, role=role, location=location, **kw)


def test_clean_cell_strips_html_markdown_and_entities():
    raw = '<strong><a href="https://x.example.com">A &amp; B</a></strong>'
    assert clean_cell(raw) == "A & B"
    assert clean_cell("**Bold** [Apply](https://x.example.com)") == "Bold Apply"
    assert clean_cell("Chicago, IL</br>Remote<br/>NYC") == "Chicago, IL, Remote, NYC"


def test_first_link_prefers_links_outside_avoid_list():
    raw = '<a href="https://simplify.jobs/p/1">S</a> <a href="https://jobs.example.com/1">A</a>'
    assert first_link(raw, avoid=("simplify.jobs",)) == "https://jobs.example.com/1"
    assert first_link('<a href="https://simplify.jobs/p/1">S</a>', avoid=("simplify.jobs",)) \
        == "https://simplify.jobs/p/1"
    assert first_link("[Apply](https://jobs.example.com/2)") == "https://jobs.example.com/2"
    assert first_link("no link here") == ""


@pytest.mark.parametrize(
    ("role", "category", "track"),
    [
        ("Machine Learning Intern", "", "AI/ML"),
        ("AI Platform Intern", "Software Engineering", "AI/ML"),
        ("Data Analyst Intern", "Data Science, AI & Machine Learning", "Data"),
        ("Backend Intern", "Data Science, AI & Machine Learning", "Data"),
        ("Backend Intern", "Software Engineering", "Software"),
        ("Email Systems Intern", "", "Software"),  # "ai" inside a word is not AI
    ],
)
def test_classify_track(role, category, track):
    assert classify_track(job(role=role, category=category)) == track


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("PhD Research Intern", True),
        ("Ph.D. Intern", True),
        ("Master's Student Intern", True),
        ("Graduate Intern", True),
        ("Undergraduate Software Intern", False),
        ("Software Intern", False),
    ],
)
def test_is_graduate_only_from_title(role, expected):
    assert is_graduate_only(job(role=role)) is expected


def test_is_graduate_only_from_list_marker():
    assert is_graduate_only(job(graduate_only=True))


@pytest.mark.parametrize(
    ("role", "years"),
    [
        ("Freshman/Sophomore Explore Intern", {"freshman", "sophomore"}),
        ("First-Year Explore Program", {"freshman"}),
        ("Sophomore and Junior Intern", {"sophomore", "junior"}),
        ("Junior/Senior Software Intern", {"junior", "senior"}),
        ("Rising Senior Intern", {"senior"}),
        ("Senior Software Engineer Intern", set()),  # seniority, not class year
        ("Junior Developer Intern", set()),
        ("Software Intern", set()),
    ],
)
def test_class_years_named(role, years):
    assert class_years_named(role) == years


def test_location_matches():
    assert location_matches("Chicago, IL", ["chicago"], include_remote=False)
    assert not location_matches("Boston, MA", ["Chicago"], include_remote=False)
    assert location_matches("Remote in USA", ["Chicago"], include_remote=True)
    assert not location_matches("Remote in USA", ["Chicago"], include_remote=False)
    assert location_matches("Anywhere", [], include_remote=False)  # no filter: keep all
    assert not location_matches("Boston, MA", [], include_remote=True)  # remote only
    assert not location_matches("Remoteville, ST", [], include_remote=True)  # whole word


def test_load_applied_csv(fixtures):
    pairs = load_applied(fixtures / "applied_sample.csv")
    assert pairs == {("example corp", "software engineering intern")}


def test_load_applied_text(fixtures):
    pairs = load_applied(fixtures / "applied_sample.txt")
    assert pairs == {
        ("example corp", "software engineering intern"),
        ("demo labs", "machine learning intern"),
        ("quant co", "*"),
    }


def test_load_applied_empty_file(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("", encoding="utf-8")
    assert load_applied(empty) == set()


def test_applied_status():
    applied = {("example corp", "software engineering intern"), ("quant co", "*")}
    assert applied_status(job(role="Software Engineering Intern"), applied) == "applied"
    assert applied_status(job(role="software engineering intern!"), applied) == "applied"
    assert applied_status(job(role="Backend Intern"), applied) == "company"
    assert applied_status(job(company="Quant Co", role="Anything"), applied) == "applied"
    assert applied_status(job(company="New Co"), applied) == ""


def test_filter_jobs_default_drops_closed_and_graduate_and_sorts_by_track():
    jobs = [
        job(role="Data Analyst Intern"),
        job(role="Software Intern", closed=True),
        job(role="PhD ML Intern"),
        job(role="Backend Intern"),
        job(role="ML Intern"),
    ]
    kept = filter_jobs(jobs, Filters())
    assert [j.role for j in kept] == ["ML Intern", "Backend Intern", "Data Analyst Intern"]
    assert [j.track for j in kept] == ["AI/ML", "Software", "Data"]


def test_filter_jobs_include_flags_and_notes():
    jobs = [
        job(role="Software Intern", closed=True, citizens_only=True, no_sponsorship=True),
        job(role="PhD Intern"),
    ]
    kept = filter_jobs(jobs, Filters(include_closed=True, include_graduate=True))
    assert len(kept) == 2
    assert kept[0].notes == ["citizenship required", "no sponsorship", "closed"]


def test_filter_jobs_class_year_keeps_untargeted_roles():
    jobs = [job(role="Software Intern"), job(role="Junior/Senior Intern"),
            job(role="Freshman/Sophomore Intern")]
    kept = filter_jobs(jobs, Filters(class_year="sophomore"))
    assert [j.role for j in kept] == ["Software Intern", "Freshman/Sophomore Intern"]
    assert kept[1].notes == ["for freshman/sophomore"]


def test_filter_jobs_applied_and_duplicates():
    jobs = [
        job(role="Software Engineering Intern"),
        job(role="Backend Intern"),
        job(role="Backend Intern"),  # same posting listed twice
    ]
    applied = {("example corp", "software engineering intern")}
    kept = filter_jobs(jobs, Filters(applied=applied))
    assert [j.role for j in kept] == ["Backend Intern"]
    assert kept[0].notes == ["already applied to another role here"]


def test_filter_jobs_categories():
    jobs = [job(category="Software Engineering Internship Roles"),
            job(role="Quant Intern", category="Quantitative Finance Internship Roles")]
    kept = filter_jobs(jobs, Filters(categories=["Software"]))
    assert [j.role for j in kept] == ["Software Intern"]


def test_render_formats():
    jobs = filter_jobs([job(role="A | B Intern", link="https://jobs.example.com/1")], Filters())
    table = render(jobs).splitlines()
    assert table[0].startswith("| # | Track | Company | Role")
    assert table[2] == (
        "| 1 | Software | Example Corp | A / B Intern | Chicago, IL |  |  "
        "| https://jobs.example.com/1 |"
    )
    rows = list(csv.DictReader(io.StringIO(render(jobs, "csv"))))
    assert rows[0]["role"] == "A | B Intern"
    assert json.loads(render(jobs, "json"))[0]["company"] == "Example Corp"
    assert render([], "table").count("\n") == 2  # header only
