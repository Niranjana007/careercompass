from datetime import date

import pytest

from career_compass.textutils import (
    detect_degree,
    detect_degree_levels,
    detect_fields,
    find_date_ranges,
    find_year_requirements,
    merged_months,
)

TODAY = date(2026, 11, 1)


def test_month_year_range():
    (r,) = find_date_ranges("Analyst | Jan 2020 - Mar 2022", TODAY)
    assert r.months == 26 and not r.open_ended


def test_present_and_numeric_formats():
    (r,) = find_date_ranges("Engineer, 06/2025 – Present", TODAY)
    assert r.open_ended and r.months == 17


def test_year_only_assumes_mid_year():
    (r,) = find_date_ranges("2019 - 2021", TODAY)
    assert r.months == 24


def test_full_month_names_and_september():
    (r,) = find_date_ranges("September 2023 to December 2023", TODAY)
    assert r.months == 3


def test_overlaps_counted_once():
    ranges = find_date_ranges("Jan 2020 - Dec 2021\nJun 2021 - Jun 2022\nJan 2024 - Jan 2025", TODAY)
    assert merged_months(ranges) == 29 + 12


def test_future_and_reversed_ranges_rejected():
    assert find_date_ranges("Jan 2030 - Present", TODAY) == []
    assert find_date_ranges("Jan 2022 - Jan 2020", TODAY) == []


@pytest.mark.parametrize("text,level", [
    ("M.Sc. in Statistics", 3),
    ("Master of Science, Data Science", 3),
    ("MS in Computer Science", 3),
    ("B.Tech in Information Technology", 2),
    ("Bachelor's degree in Economics", 2),
    ("PhD in Physics", 4),
    ("Diploma in Electronics", 1),
])
def test_degree_levels(text, level):
    assert detect_degree(text)[0] == level


def test_ms_excel_is_not_a_masters_degree():
    assert detect_degree("Advanced MS Excel and MS Office") is None


def test_multiple_degree_levels_in_requirement():
    assert detect_degree_levels("Bachelor's or Master's degree in CS") == [2, 3]


def test_fields_prefer_specific():
    assert detect_fields("Computer Science and Engineering") == ["Computer Science", "Engineering"]
    assert detect_fields("Applied Mathematics") == ["Applied Mathematics"]


def test_year_requirements():
    hits = find_year_requirements("- 3+ years of experience with Python\n- 2-4 years professional experience")
    assert [(lo, hi) for lo, hi, _ in hits] == [(3.0, None), (2.0, 4.0)]


def test_year_requirements_ignore_degree_length():
    assert find_year_requirements("A 4 year degree in engineering is required") == []
    assert find_year_requirements("4-year degree; experience preferred") == []
