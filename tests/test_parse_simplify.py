"""Tests for tools/parse_simplify.py against the fake fixture tests/fixtures/simplify_sample.md."""

import json

import pytest
from parse_simplify import main, parse_simplify, section_name


@pytest.fixture
def jobs(fixtures):
    return parse_simplify((fixtures / "simplify_sample.md").read_text(encoding="utf-8"))


def test_section_name_strips_marks_and_emoji():
    assert section_name("## 💻 Software Engineering Internship Roles") == \
        "Software Engineering Internship Roles"


def test_parses_every_row_in_internship_sections(jobs):
    assert len(jobs) == 8
    assert {j.category for j in jobs} == {
        "Software Engineering Internship Roles",
        "Data Science, AI & Machine Learning Internship Roles",
        "Quantitative Finance Internship Roles",
    }
    assert all(j.source == "simplify" for j in jobs)


def test_first_row_fields(jobs):
    first = jobs[0]
    assert first.company == "Example Corp"
    assert first.role == "Software Engineering Intern"
    assert first.location == "Chicago, IL"
    assert first.link == "https://jobs.example.com/1"  # company link, not simplify.jobs
    assert first.age == "2d"


def test_continuation_row_and_multi_location(jobs):
    backend = jobs[1]
    assert backend.company == "Example Corp"  # "↳" row inherits the company above
    assert backend.role == "Backend Intern"  # emoji marker removed from the title
    assert backend.location == "Atlanta, GA, NYC, Remote in USA"
    assert backend.no_sponsorship


def test_emoji_markers(jobs):
    by_role = {j.role: j for j in jobs}
    assert by_role["ML Research Intern"].graduate_only
    assert by_role["Software Intern"].closed
    assert by_role["Software Intern"].link == ""
    assert by_role["Machine Learning Intern"].citizens_only


def test_ignores_non_internship_sections():
    text = "## Legend\n<table><tr><td>a</td><td>b</td><td>c</td><td>d</td><td>e</td></tr></table>"
    assert parse_simplify(text) == []


def run(capsys, *args):
    assert main(list(args)) == 0
    return capsys.readouterr().out


def test_cli_default_filters(capsys, fixtures):
    out = run(capsys, str(fixtures / "simplify_sample.md"), "--format", "json",
              "-l", "Chicago", "-l", "Atlanta", "--remote", "--class-year", "sophomore",
              "--applied", str(fixtures / "applied_sample.csv"))
    rows = json.loads(out)
    # Dropped: applied role, graduate-only, closed, junior/senior only, Boston,
    # and the Quant section (not a default category).
    assert [(r["company"], r["role"]) for r in rows] == [
        ("Demo Labs", "Machine Learning Intern"),
        ("Example Corp", "Backend Intern"),
    ]
    assert rows[1]["notes"] == ["already applied to another role here", "no sponsorship"]


def test_cli_all_categories_and_includes(capsys, fixtures):
    out = run(capsys, str(fixtures / "simplify_sample.md"), "--format", "json",
              "--category", "", "--include-closed", "--include-graduate")
    assert len(json.loads(out)) == 8


def test_cli_category_filter(capsys, fixtures):
    out = run(capsys, str(fixtures / "simplify_sample.md"), "--format", "json",
              "--category", "Quantitative")
    assert [r["company"] for r in json.loads(out)] == ["Quant Co"]
