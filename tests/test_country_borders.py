import csv
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from backend_game import connect_neighboring_countries
from country import Unknown_country, all_countries_available, call_country_by_name


@pytest.fixture
def connected_countries():
    saved_neighbors = {
        country.name: list(country.neighboring_countries)
        for country in all_countries_available
    }
    try:
        connect_neighboring_countries(all_countries_available)
        yield [c for c in all_countries_available if c != Unknown_country]
    finally:
        for country in all_countries_available:
            country.neighboring_countries = saved_neighbors[country.name]


def test_borders_csv_uses_exact_unique_game_country_names():
    valid_names = {c.name for c in all_countries_available if c != Unknown_country}
    csv_path = os.path.join(
        os.path.dirname(__file__), "..", "data", "important", "country_borders.csv"
    )
    with open(csv_path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert header == ["country_a", "country_b"]
        seen = set()
        for country_a, country_b in reader:
            assert country_a in valid_names, f"Unknown country_a: {country_a!r}"
            assert country_b in valid_names, f"Unknown country_b: {country_b!r}"
            assert country_a != country_b, f"Self-loop: {country_a!r}"
            pair = tuple(sorted((country_a, country_b)))
            assert pair not in seen, f"Duplicate edge: {pair!r}"
            seen.add(pair)


def test_connections_are_symmetric_unique_and_have_no_self_loops(connected_countries):
    by_name = {c.name: c for c in connected_countries}
    for country in connected_countries:
        neighbors = country.neighboring_countries
        assert country.name not in neighbors, f"Self-loop on {country.name}"
        assert len(neighbors) == len(set(neighbors)), f"Duplicates on {country.name}"
        for neighbor_name in neighbors:
            assert neighbor_name in by_name
            assert country.name in by_name[neighbor_name].neighboring_countries


@pytest.mark.parametrize(
    "country_a,country_b",
    [
        ("Burundi", "Republic of the Congo"),
        ("Cameroon", "Guinea"),
        ("Cameroon", "Niger"),
        ("Democratic Republic of the Congo", "Sudan"),
        ("Gabon", "Guinea"),
        ("Guinea", "Indonesia"),
        ("Kenya", "Sudan"),
        ("Republic of the Congo", "Rwanda"),
        ("Republic of the Congo", "Sudan"),
        ("Republic of the Congo", "Tanzania"),
        ("Republic of the Congo", "Uganda"),
        ("Republic of the Congo", "Zambia"),
        ("Sudan", "Uganda"),
    ],
)
def test_false_substring_and_south_sudan_borders_removed(
    connected_countries, country_a, country_b
):
    a = call_country_by_name(country_a)
    b = call_country_by_name(country_b)
    assert country_b not in a.neighboring_countries
    assert country_a not in b.neighboring_countries


@pytest.mark.parametrize(
    "country_a,country_b",
    [
        ("Brazil", "France"),
        ("France", "Netherlands"),
        ("France", "Suriname"),
    ],
)
def test_overseas_france_borders_intentionally_excluded(
    connected_countries, country_a, country_b
):
    a = call_country_by_name(country_a)
    b = call_country_by_name(country_b)
    assert country_b not in a.neighboring_countries
    assert country_a not in b.neighboring_countries


@pytest.mark.parametrize(
    "country_a,country_b",
    [
        ("Angola", "Republic of the Congo"),
        ("China", "Hong Kong"),
        ("China", "Macao"),
        ("Dominican Republic", "Haiti"),
        ("Equatorial Guinea", "Cameroon"),
        ("Equatorial Guinea", "Gabon"),
        ("Guinea", "Guinea-Bissau"),
        ("Guinea-Bissau", "Senegal"),
        ("Indonesia", "Papua New Guinea"),
        ("Indonesia", "Timor-Leste"),
        ("Niger", "Nigeria"),
        ("Nigeria", "Cameroon"),
        ("Palestine", "Egypt"),
        ("Palestine", "Israel"),
        ("Palestine", "Jordan"),
    ],
)
def test_real_land_borders_present(connected_countries, country_a, country_b):
    a = call_country_by_name(country_a)
    b = call_country_by_name(country_b)
    assert country_b in a.neighboring_countries
    assert country_a in b.neighboring_countries
