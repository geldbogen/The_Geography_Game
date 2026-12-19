import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

import category as category_module
from category import Category


@pytest.fixture
def isolated_category_globals():
    saved_all = list(category_module.all_categories)
    saved_names = list(category_module.all_categories_names_and_clusters)
    saved_map = {
        k: list(v) for k, v in category_module.dictionary_attribute_name_to_attribute.items()
    }
    category_module.all_categories.clear()
    category_module.all_categories_names_and_clusters.clear()
    category_module.dictionary_attribute_name_to_attribute.clear()
    try:
        yield
    finally:
        category_module.all_categories[:] = saved_all
        category_module.all_categories_names_and_clusters[:] = saved_names
        category_module.dictionary_attribute_name_to_attribute.clear()
        category_module.dictionary_attribute_name_to_attribute.update(saved_map)


def test_end_only_category_is_lookupable_but_excluded_from_normal_rolls(
    isolated_category_globals,
):
    end_cat = Category(
        name="Country size (higher is better).csv",
        is_active=False,
        treat_missing_data_as_bad=False,
        difficulty=1,
        cluster="end only",
        is_end_only=True,
    )

    assert end_cat in category_module.all_categories
    assert category_module.dictionary_attribute_name_to_attribute[end_cat.name] == [end_cat]
    assert end_cat.name not in category_module.all_categories_names_and_clusters
    assert "end only" not in category_module.all_categories_names_and_clusters
    assert "end only" not in category_module.dictionary_attribute_name_to_attribute


def test_regular_clustered_category_still_registers_for_rolls(isolated_category_globals):
    cat = Category(
        name="NormalAttr.csv",
        is_active=False,
        treat_missing_data_as_bad=False,
        difficulty=1,
        cluster="misc",
        is_end_only=False,
    )

    assert cat in category_module.all_categories
    assert category_module.dictionary_attribute_name_to_attribute[cat.name] == [cat]
    assert category_module.dictionary_attribute_name_to_attribute["misc"] == [cat]
    assert "misc" in category_module.all_categories_names_and_clusters
