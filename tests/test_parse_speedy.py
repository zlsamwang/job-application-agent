"""Tests for tools/parse_speedy.py against the fake fixture tests/fixtures/speedy_sample.md."""

import json

import pytest
from parse_speedy import main, map_headers, parse_speedy, split_row


@pytest.fixture
def jobs(fixtures):
    return parse_speedy((fixtures / "speedy_sample.md").read_text(encoding="utf-8"))


def test_split_row_keeps_pipes_inside_html():
    row = '| <a href="https://x.example.com" title="a|b">Co</a> | Intern | Remote |'
    assert split_row(row) == ['<a href="https://x.example.com" title="a|b">Co</a>',
                              "Intern", "Remote"]


def test_map_headers_by_name_not_position():
    assert map_headers(["Position", "Company", "Posting", "Age"]) == {
        "role": 0, "company": 1, "link": 2, "age": 3,
    }


def test_parses_both_tables_with_different_columns(jobs):
    assert [(j.company, j.category) for j in jobs] == [
        ("Example Corp", "FAANG+"),
        ("Acme", "FAANG+"),
        ("Sample Inc", "Other"),
        ("Fake Co", "Other"),
    ]
    assert all(j.source == "speedy" for j in jobs)


def test_row_fields(jobs):
    first = jobs[0]
    assert first.role == "Software Engineer Intern"
    assert first.location == "Chicago, IL"
    assert first.salary == "$45/hr"
    assert first.link == "https://jobs.example.com/10"  # posting link, not company homepage
    assert first.age == "3d"
    assert jobs[2].salary == ""  # second table has no Salary column
    assert jobs[2].link == "https://sample.example.com/12"  # Markdown link


def test_ignores_tables_without_company_and_role():
    text = "| Name | Value |\n|---|---|\n| a | b |\n"
    assert parse_speedy(text) == []


def test_link_falls_back_to_company_link():
    text = ("| Company | Position | Location |\n|---|---|---|\n"
            '| <a href="https://co.example.com">Co</a> | Intern | Remote |\n')
    assert parse_speedy(text)[0].link == "https://co.example.com"


def run(capsys, *args):
    assert main(list(args)) == 0
    return capsys.readouterr().out


def test_cli_filters(capsys, fixtures):
    out = run(capsys, str(fixtures / "speedy_sample.md"), "--format", "json",
              "-l", "Chicago", "-l", "Atlanta", "--remote", "--class-year", "sophomore",
              "--applied", str(fixtures / "applied_sample.csv"))
    rows = json.loads(out)
    # Dropped: PhD role (graduate-only) and New York (location).
    assert [r["company"] for r in rows] == ["Example Corp", "Sample Inc"]
    assert rows[0]["notes"] == ["already applied to another role here"]
    assert rows[1]["notes"] == ["for freshman/sophomore"]


def test_cli_class_year_excludes_other_years(capsys, fixtures):
    out = run(capsys, str(fixtures / "speedy_sample.md"), "--format", "json",
              "--class-year", "junior", "--include-graduate")
    assert [r["company"] for r in json.loads(out)] == ["Acme", "Fake Co", "Example Corp"]


def test_cli_applied_text_list_blocks_company(capsys, fixtures, tmp_path):
    applied = tmp_path / "applied.txt"
    applied.write_text("Acme\n", encoding="utf-8")
    out = run(capsys, str(fixtures / "speedy_sample.md"), "--format", "csv",
              "--include-graduate", "--applied", str(applied))
    assert "Acme" not in out
    assert out.splitlines()[0] == "track,company,role,location,age,notes,link"
