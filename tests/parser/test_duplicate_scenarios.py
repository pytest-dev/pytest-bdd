from __future__ import annotations

import warnings

import pytest

from pytest_bdd.feature import get_feature
from pytest_bdd.parser import FeatureParser


@pytest.mark.parametrize(
    ("scenarios", "first", "second"),
    [
        ("Scenario: Repeat\nScenario: Repeat", 2, 3),
        ("Rule: One\n  Scenario: Repeat\n  Scenario: Repeat", 3, 4),
        ("Rule: One\n  Scenario: Repeat\nRule: Two\n  Scenario: Repeat", 3, 5),
        ("Scenario: Repeat\nScenario Outline: Repeat\n  Examples:\n    | n |\n    | 1 |\n    | 2 |", 2, 3),
    ],
)
def test_duplicate_scenario_warns_once_and_keeps_last(tmp_path, scenarios, first, second):
    path = tmp_path / "duplicate.feature"
    path.write_text(f"Feature: Example\n{scenarios}\n", encoding="utf-8")

    message = rf"Duplicate scenario 'Repeat'.*duplicate\.feature on line {second} replaces the scenario on line {first}"
    with pytest.warns(UserWarning, match=message) as caught:
        feature = get_feature(str(tmp_path), path.name)

    with warnings.catch_warnings():
        warnings.simplefilter("error", UserWarning)
        assert get_feature(str(tmp_path), path.name) is feature

    assert len(caught) == 1
    assert caught[0].filename == str(path)
    assert caught[0].lineno == second
    assert feature.scenarios["Repeat"].line_number == second


def test_scenario_names_are_local_to_each_feature(tmp_path):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for filename in ("first.feature", "second.feature"):
            path = tmp_path / filename
            path.write_text("Feature: Example\nScenario: One\nScenario: Two\n", encoding="utf-8")
            assert list(get_feature(str(tmp_path), filename).scenarios) == ["One", "Two"]


def test_duplicate_scenario_warning_filters(tmp_path):
    path = tmp_path / "duplicate.feature"
    path.write_text("Feature: Example\nScenario: Repeat\nScenario: Repeat\n", encoding="utf-8")
    parser = FeatureParser(str(tmp_path), path.name)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with pytest.raises(UserWarning, match="Duplicate scenario"):
            parser.parse()
        warnings.filterwarnings("ignore", message="Duplicate scenario")
        assert parser.parse().scenarios["Repeat"].line_number == 3
