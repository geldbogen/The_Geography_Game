import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

import global_definitions
from category import Category
from country import Country
from local_attribute import LocalAttribute
from player import Player


@pytest.fixture
def player_with_neighbor(monkeypatch):
    saved_players = dict(global_definitions.all_players)
    saved_categories = list(global_definitions.all_categories)
    saved_names = list(global_definitions.all_categories_names_and_clusters)
    saved_map = {
        k: list(v) for k, v in global_definitions.dictionary_attribute_name_to_attribute.items()
    }
    saved_countries = list(global_definitions.all_countries_available)
    saved_country_map = dict(global_definitions.country_name_to_country_dict)

    try:
        attacker = Player(color=(255, 0, 0), name="TestAttacker")
        defender = Player(color=(0, 0, 255), name="TestDefender")
        country_a = Country(xcoordinate=[0], ycoordinate=[0], name="TestLandA", continent="Europe")
        country_b = Country(xcoordinate=[1], ycoordinate=[1], name="TestLandB", continent="Europe")
        country_a.owner = attacker
        country_b.owner = defender
        country_a.neighboring_countries = [country_b.name]
        attacker.list_of_possessed_countries = [country_a]
        defender.list_of_possessed_countries = [country_b]

        losing_cat = Category(
            name="AlwaysLose.csv",
            is_active=False,
            treat_missing_data_as_bad=False,
            difficulty=1,
            is_end_only=False,
        )
        country_a.dict_of_attributes[losing_cat.name] = LocalAttribute(value=1.0, rank=10)
        country_b.dict_of_attributes[losing_cat.name] = LocalAttribute(value=10.0, rank=1)

        winning_cat = Category(
            name="AlwaysWin.csv",
            is_active=False,
            treat_missing_data_as_bad=False,
            difficulty=1,
            is_end_only=False,
        )
        country_a.dict_of_attributes[winning_cat.name] = LocalAttribute(value=10.0, rank=1)
        country_b.dict_of_attributes[winning_cat.name] = LocalAttribute(value=1.0, rank=10)

        yield attacker, losing_cat, winning_cat
    finally:
        global_definitions.all_players.clear()
        global_definitions.all_players.update(saved_players)
        global_definitions.all_categories[:] = saved_categories
        global_definitions.all_categories_names_and_clusters[:] = saved_names
        global_definitions.dictionary_attribute_name_to_attribute.clear()
        global_definitions.dictionary_attribute_name_to_attribute.update(saved_map)
        global_definitions.all_countries_available[:] = saved_countries
        global_definitions.country_name_to_country_dict.clear()
        global_definitions.country_name_to_country_dict.update(saved_country_map)


def test_get_good_attribute_stops_after_10_iterations(player_with_neighbor, monkeypatch):
    attacker, losing_cat, _ = player_with_neighbor
    calls = 0

    def fake_pick(list_of_clusters):
        nonlocal calls
        calls += 1
        attacker.current_clustername = losing_cat.name
        return losing_cat

    monkeypatch.setattr(attacker, "get_random_attribute_with_cluster", fake_pick)
    clusters = [losing_cat.name]

    result = attacker.get_good_attribute(list_of_clusters=clusters)

    assert calls == 10
    assert result is losing_cat
    assert clusters == []


def test_get_good_attribute_exits_early_when_passing_found(player_with_neighbor, monkeypatch):
    attacker, losing_cat, winning_cat = player_with_neighbor
    picks = [losing_cat, losing_cat, winning_cat]
    calls = 0

    def fake_pick(list_of_clusters):
        nonlocal calls
        cat = picks[calls]
        calls += 1
        attacker.current_clustername = cat.name
        return cat

    monkeypatch.setattr(attacker, "get_random_attribute_with_cluster", fake_pick)
    clusters = [losing_cat.name, winning_cat.name]

    result = attacker.get_good_attribute(list_of_clusters=clusters)

    assert calls == 3
    assert result is winning_cat
    assert clusters == [losing_cat.name]


def test_get_good_attribute_handles_locked_country_with_default_probability(
    player_with_neighbor, monkeypatch
):
    attacker, losing_cat, _ = player_with_neighbor
    # Completely lock attacker's only country (no attackable neighbors)
    attacker.list_of_possessed_countries[0].neighboring_countries = []
    calls = 0

    def fake_pick(list_of_clusters):
        nonlocal calls
        calls += 1
        attacker.current_clustername = losing_cat.name
        return losing_cat

    monkeypatch.setattr(attacker, "get_random_attribute_with_cluster", fake_pick)

    # With at_least_one_win=False, default probability 0.5 passes threshold=0.25 on attempt 1
    clusters = [losing_cat.name]
    result = attacker.get_good_attribute(at_least_one_win=False, list_of_clusters=clusters)
    assert calls == 1
    assert result is losing_cat
    assert clusters == []

    # With default at_least_one_win=True, it still never divides by zero and stops after 10
    calls = 0
    clusters = [losing_cat.name]
    result = attacker.get_good_attribute(list_of_clusters=clusters)
    assert calls == 10
    assert result is losing_cat
    assert clusters == []
