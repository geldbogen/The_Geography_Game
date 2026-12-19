import os
import sys
import types
import pytest

# Add src to the path so we can import modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

import global_definitions
from backend_game import BackendGame
try:
    from category import Category
except ModuleNotFoundError as exc:
    if exc.name != "flag":
        raise
    # shortcut: src/category.py has an unused `import flag` missing in this env; remove once installed or dropped.
    sys.modules["flag"] = types.ModuleType("flag")
    try:
        from category import Category
    finally:
        sys.modules.pop("flag", None)
from country import Country
from local_attribute import LocalAttribute
from player import Player, mr_nobody


@pytest.fixture
def attack_setup():
    orig_players = global_definitions.all_players.copy()
    orig_categories = global_definitions.all_categories.copy()
    orig_clusters = global_definitions.all_categories_names_and_clusters.copy()
    orig_attr_map = {k: v.copy() for k, v in global_definitions.dictionary_attribute_name_to_attribute.items()}
    orig_nobody_countries = mr_nobody.list_of_possessed_countries.copy()

    try:
        attacker = Player(color=(255, 0, 0), name="Alice")
        defender = Player(color=(0, 0, 255), name="Bob")
        category = Category(
            name="TestAttr",
            is_active=True,
            treat_missing_data_as_bad=False,
            difficulty=1,
            is_end_only=True,
        )

        country_a = Country(xcoordinate=[0], ycoordinate=[0], name="Attackerland", is_in_game=False)
        country_b = Country(xcoordinate=[1], ycoordinate=[1], name="Defenderland", is_in_game=False)

        country_a.owner = attacker
        attacker.list_of_possessed_countries = [country_a]
        country_b.owner = defender
        defender.list_of_possessed_countries = [country_b]

        game = BackendGame.__new__(BackendGame)
        game.active_player = attacker
        game.current_attribute = category
        game.chosen_country_1 = country_a
        game.chosen_country_2 = country_b
        game.winning_condition = "number of countries"
        game.hideout_dict_for_dash = {
            "selected": [],
            "player_color_dict": {attacker.name: "red", defender.name: "blue"},
            "country_owner_dict": {
                country_a.name: attacker.name,
                country_b.name: defender.name,
            },
        }

        yield game, attacker, defender, country_a, country_b, category
    finally:
        global_definitions.all_players.clear()
        global_definitions.all_players.update(orig_players)
        global_definitions.all_categories[:] = orig_categories
        global_definitions.all_categories_names_and_clusters[:] = orig_clusters
        global_definitions.dictionary_attribute_name_to_attribute.clear()
        global_definitions.dictionary_attribute_name_to_attribute.update(orig_attr_map)
        mr_nobody.list_of_possessed_countries[:] = orig_nobody_countries


def _set_attrs(category, country_a, attr_a, country_b, attr_b):
    country_a.dict_of_attributes[category.name] = attr_a
    country_b.dict_of_attributes[category.name] = attr_b


@pytest.mark.parametrize(
    "attr_a, attr_b, expected_result",
    [
        (LocalAttribute(value=10.0, rank=1), LocalAttribute(value=5.0, rank=5), "win"),
        (LocalAttribute(value=10.0, rank=1), LocalAttribute(value=1.0, rank=101), "hard defeat"),
    ],
)
def test_attack_win_and_hard_defeat_claim_defender_country(attack_setup, attr_a, attr_b, expected_result):
    game, attacker, defender, country_a, country_b, category = attack_setup
    _set_attrs(category, country_a, attr_a, country_b, attr_b)

    result = game.attack_backend()

    assert result == expected_result
    assert country_a.owner is attacker
    assert country_b.owner is attacker
    assert attacker.list_of_possessed_countries == [country_a, country_b]
    assert defender.list_of_possessed_countries == []
    assert game.hideout_dict_for_dash["country_owner_dict"] == {
        country_a.name: attacker.name,
        country_b.name: attacker.name,
    }


def test_attack_hard_defeat_claims_unowned_country(attack_setup):
    game, attacker, _, country_a, country_b, category = attack_setup
    country_b.owner = mr_nobody
    game.hideout_dict_for_dash["country_owner_dict"][country_b.name] = mr_nobody.name
    _set_attrs(
        category,
        country_a,
        LocalAttribute(value=10.0, rank=1),
        country_b,
        LocalAttribute(value=1.0, rank=101),
    )

    result = game.attack_backend()

    assert result == "hard defeat"
    assert country_b.owner is attacker
    assert attacker.list_of_possessed_countries == [country_a, country_b]
    assert game.hideout_dict_for_dash["country_owner_dict"] == {
        country_a.name: attacker.name,
        country_b.name: attacker.name,
    }


def test_attack_loose_against_player_transfers_attacker_country_to_defender(attack_setup):
    game, attacker, defender, country_a, country_b, category = attack_setup
    _set_attrs(
        category,
        country_a,
        LocalAttribute(value=5.0, rank=10),
        country_b,
        LocalAttribute(value=10.0, rank=2),
    )

    result = game.attack_backend()

    assert result == "loose"
    assert country_a.owner is defender
    assert country_b.owner is defender
    assert attacker.list_of_possessed_countries == []
    assert defender.list_of_possessed_countries == [country_b, country_a]
    assert game.hideout_dict_for_dash["country_owner_dict"] == {
        country_a.name: defender.name,
        country_b.name: defender.name,
    }


def test_attack_loose_against_nobody_does_not_transfer_country(attack_setup):
    game, attacker, _, country_a, country_b, category = attack_setup
    country_b.owner = mr_nobody
    game.hideout_dict_for_dash["country_owner_dict"][country_b.name] = mr_nobody.name
    nobody_before = mr_nobody.list_of_possessed_countries.copy()
    _set_attrs(
        category,
        country_a,
        LocalAttribute(value=5.0, rank=10),
        country_b,
        LocalAttribute(value=10.0, rank=2),
    )

    result = game.attack_backend()

    assert result == "loose"
    assert country_a.owner is attacker
    assert country_b.owner is mr_nobody
    assert attacker.list_of_possessed_countries == [country_a]
    assert mr_nobody.list_of_possessed_countries == nobody_before
    assert game.hideout_dict_for_dash["country_owner_dict"] == {
        country_a.name: attacker.name,
        country_b.name: mr_nobody.name,
    }


def test_attack_loose_against_self_does_not_transfer_or_duplicate(attack_setup):
    game, attacker, _, country_a, country_b, category = attack_setup
    country_b.owner = attacker
    attacker.list_of_possessed_countries = [country_a, country_b]
    game.hideout_dict_for_dash["country_owner_dict"][country_b.name] = attacker.name
    _set_attrs(
        category,
        country_a,
        LocalAttribute(value=5.0, rank=10),
        country_b,
        LocalAttribute(value=10.0, rank=2),
    )

    result = game.attack_backend()

    assert result == "loose"
    assert country_a.owner is attacker
    assert country_b.owner is attacker
    assert attacker.list_of_possessed_countries == [country_a, country_b]
    assert game.hideout_dict_for_dash["country_owner_dict"] == {
        country_a.name: attacker.name,
        country_b.name: attacker.name,
    }


@pytest.mark.parametrize(
    "attr_a, attr_b, expected_result",
    [
        (LocalAttribute(value=10.0, rank=3), LocalAttribute(value=10.0, rank=3), "draw"),
        (LocalAttribute(value=0.0, rank=0), LocalAttribute(value=10.0, rank=3), "no data"),
    ],
)
def test_attack_draw_and_no_data_do_not_transfer_country(attack_setup, attr_a, attr_b, expected_result):
    game, attacker, defender, country_a, country_b, category = attack_setup
    _set_attrs(category, country_a, attr_a, country_b, attr_b)

    result = game.attack_backend()

    assert result == expected_result
    assert country_a.owner is attacker
    assert country_b.owner is defender
    assert attacker.list_of_possessed_countries == [country_a]
    assert defender.list_of_possessed_countries == [country_b]
    assert game.hideout_dict_for_dash["country_owner_dict"] == {
        country_a.name: attacker.name,
        country_b.name: defender.name,
    }


@pytest.mark.parametrize("chosen_1_is_none, chosen_2_is_none", [(True, False), (False, True), (True, True)])
def test_attack_with_none_country_raises_value_error(attack_setup, chosen_1_is_none, chosen_2_is_none):
    game, attacker, defender, country_a, country_b, _ = attack_setup
    if chosen_1_is_none:
        game.chosen_country_1 = None
    if chosen_2_is_none:
        game.chosen_country_2 = None

    with pytest.raises(ValueError):
        game.attack_backend()

    assert country_a.owner is attacker
    assert country_b.owner is defender
    assert attacker.list_of_possessed_countries == [country_a]
    assert defender.list_of_possessed_countries == [country_b]
    assert game.hideout_dict_for_dash["country_owner_dict"] == {
        country_a.name: attacker.name,
        country_b.name: defender.name,
    }


@pytest.mark.parametrize(
    "attr_a, attr_b, expected_result",
    [
        (LocalAttribute(value=10.0, rank=1), LocalAttribute(value=5.0, rank=5), "win"),
        (LocalAttribute(value=10.0, rank=1), LocalAttribute(value=1.0, rank=101), "hard defeat"),
    ],
)
def test_attack_win_and_hard_defeat_against_self_do_not_mutate_order(attack_setup, attr_a, attr_b, expected_result):
    game, attacker, _, country_a, country_b, category = attack_setup
    country_b.owner = attacker
    attacker.list_of_possessed_countries = [country_b, country_a]
    game.hideout_dict_for_dash["country_owner_dict"][country_b.name] = attacker.name
    _set_attrs(category, country_a, attr_a, country_b, attr_b)

    result = game.attack_backend()

    assert result == expected_result
    assert country_b.owner is attacker
    assert attacker.list_of_possessed_countries == [country_b, country_a]


def test_retriggered_loose_attack_does_not_crash_or_duplicate(attack_setup):
    game, attacker, defender, country_a, country_b, category = attack_setup
    _set_attrs(
        category,
        country_a,
        LocalAttribute(value=5.0, rank=10),
        country_b,
        LocalAttribute(value=10.0, rank=2),
    )

    assert game.attack_backend() == "loose"
    assert game.attack_backend() == "loose"

    assert country_a.owner is defender
    assert attacker.list_of_possessed_countries == []
    assert defender.list_of_possessed_countries == [country_b, country_a]


def test_claim_country_backend_failed_remove_leaves_state_unchanged(attack_setup):
    game, attacker, defender, country_a, country_b, _ = attack_setup

    with pytest.raises(ValueError):
        game.claim_country_backend(attacker, defender, country_b)

    assert country_b.owner is defender
    assert attacker.list_of_possessed_countries == [country_a]
    assert defender.list_of_possessed_countries == [country_b]
    assert game.hideout_dict_for_dash["country_owner_dict"] == {
        country_a.name: attacker.name,
        country_b.name: defender.name,
    }


def test_next_turn_ends_two_player_game_when_player_loses_last_country(attack_setup):
    game, attacker, defender, country_a, country_b, category = attack_setup
    game.list_of_players = [attacker, defender]
    game.active_player_counter = 0
    game.number_of_rounds = 10
    game.which_round_counter = 0
    game.peacemode = False
    game.list_of_clusters = []
    _set_attrs(
        category,
        country_a,
        LocalAttribute(value=5.0, rank=10),
        country_b,
        LocalAttribute(value=10.0, rank=2),
    )

    assert game.attack_backend() == "loose"
    assert game.go_to_next_turn_and_check_if_game_should_end() is True
    assert game.chosen_country_1 is None
    assert game.chosen_country_2 is None


def test_next_turn_skips_eliminated_player_in_three_player_game(attack_setup, monkeypatch):
    game, attacker, defender, country_a, country_b, _ = attack_setup
    third = Player(color=(0, 255, 0), name="Carol")
    country_c = Country(xcoordinate=[2], ycoordinate=[2], name="Thirdland", is_in_game=False)
    country_c.owner = third
    third.list_of_possessed_countries = [country_c]
    country_c.neighboring_countries = [country_b.name]
    monkeypatch.setitem(global_definitions.country_name_to_country_dict, country_b.name, country_b)

    playable_category = Category(
        name="PlayableAttr",
        is_active=False,
        treat_missing_data_as_bad=False,
        difficulty=1,
        is_end_only=False,
    )
    country_a.dict_of_attributes[playable_category.name] = LocalAttribute(value=10.0, rank=1)
    country_b.dict_of_attributes[playable_category.name] = LocalAttribute(value=1.0, rank=101)
    country_c.dict_of_attributes[playable_category.name] = LocalAttribute(value=20.0, rank=1)

    game.current_attribute = playable_category
    game.list_of_players = [attacker, defender, third]
    game.active_player_counter = 0
    game.number_of_rounds = 5
    game.which_round_counter = 0
    game.peacemode = False
    game.list_of_clusters = [playable_category.name]

    assert game.attack_backend() == "hard defeat"
    assert defender.list_of_possessed_countries == []
    assert game.go_to_next_turn_and_check_if_game_should_end() is False
    assert game.active_player is third
    assert game.current_attribute is playable_category


def test_next_turn_ends_when_skipping_eliminated_player_reaches_round_limit(attack_setup):
    game, attacker, defender, _, _, _ = attack_setup
    third = Player(color=(0, 255, 0), name="Carol")
    game.list_of_players = [attacker, defender, third]
    game.active_player = defender
    game.active_player_counter = 1
    game.number_of_rounds = 1
    game.which_round_counter = 0
    game.peacemode = False
    game.list_of_clusters = []

    assert game.go_to_next_turn_and_check_if_game_should_end() is True


def test_win_analysis_counts_hard_defeat_as_win(attack_setup, monkeypatch):
    _, attacker, _, country_a, country_b, _ = attack_setup
    playable_category = Category(
        name="HardDefeatAttr",
        is_active=False,
        treat_missing_data_as_bad=False,
        difficulty=1,
        is_end_only=False,
    )
    country_a.neighboring_countries = [country_b.name]
    monkeypatch.setitem(global_definitions.country_name_to_country_dict, country_b.name, country_b)
    _set_attrs(
        playable_category,
        country_a,
        LocalAttribute(value=10.0, rank=1),
        country_b,
        LocalAttribute(value=1.0, rank=101),
    )

    assert country_a.win_analysis(playable_category) == {
        "win": 1,
        "no data": 0,
        "draw": 0,
        "loose": 0,
    }
    assert attacker.get_good_attribute(list_of_clusters=[playable_category.name]) is playable_category
