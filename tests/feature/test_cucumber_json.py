"""Test cucumber json output."""

from __future__ import annotations

import json
import os.path
import textwrap
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from _pytest.pytester import Pytester, RunResult


def runandparse(pytester: Pytester, *args: Any) -> tuple[RunResult, list[dict[str, Any]]]:
    """Run tests in testdir and parse json output."""
    resultpath = pytester.path.joinpath("cucumber.json")
    result = pytester.runpytest(f"--cucumberjson={resultpath}", "-s", *args)
    with resultpath.open() as f:
        jsonobject = json.load(f)
    return result, jsonobject


class OfType:
    """Helper object to help compare object type to initialization type"""

    def __init__(self, type: type | None = None) -> None:
        self.type = type

    def __eq__(self, other: object) -> bool:
        return isinstance(other, self.type) if self.type else True


def test_step_trace(pytester):
    """Test step trace."""
    pytester.makefile(
        ".ini",
        pytest=textwrap.dedent(
            """
    [pytest]
    markers =
        scenario-passing-tag
        scenario-failing-tag
        scenario-outline-passing-tag
        feature-tag
    """
        ),
    )
    pytester.makefile(
        ".feature",
        test=textwrap.dedent(
            """
    @feature-tag
    Feature: One passing scenario, one failing scenario
    This is a feature description

        @scenario-passing-tag
        Scenario: Passing
            This is a scenario description

            Given a passing step
            And some other passing step

        @scenario-failing-tag
        Scenario: Failing
            Given a passing step
            And a failing step

        @scenario-outline-passing-tag
        Scenario Outline: Passing outline
            Given type <type> and value <value>

            Examples: example1
            | type    | value  |
            | str     | hello  |
            | int     | 42     |
            | float   | 1.0    |
    """
        ),
    )
    pytester.makepyfile(
        textwrap.dedent(
            """
        import pytest
        from pytest_bdd import given, when, scenario, parsers

        @given('a passing step')
        def _():
            return 'pass'

        @given('some other passing step')
        def _():
            return 'pass'

        @given('a failing step')
        def _():
            raise Exception('Error')

        @given(parsers.parse('type {type} and value {value}'))
        def _():
            return 'pass'

        @scenario('test.feature', 'Passing')
        def test_passing():
            pass

        @scenario('test.feature', 'Failing')
        def test_failing():
            pass

        @scenario('test.feature', 'Passing outline')
        def test_passing_outline():
            pass
    """
        )
    )
    result, jsonobject = runandparse(pytester)
    result.assert_outcomes(passed=4, failed=1)

    assert result.ret
    expected = [
        {
            "description": "This is a feature description",
            "elements": [
                {
                    "description": "This is a scenario description",
                    "id": "test_passing",
                    "keyword": "Scenario",
                    "line": 6,
                    "name": "Passing",
                    "steps": [
                        {
                            "keyword": "Given",
                            "line": 9,
                            "match": {"location": ""},
                            "name": "a passing step",
                            "result": {"status": "passed", "duration": OfType(int)},
                        },
                        {
                            "keyword": "And",
                            "line": 10,
                            "match": {"location": ""},
                            "name": "some other passing step",
                            "result": {"status": "passed", "duration": OfType(int)},
                        },
                    ],
                    "tags": [{"name": "scenario-passing-tag", "line": 5}],
                    "type": "scenario",
                },
                {
                    "description": "",
                    "id": "test_failing",
                    "keyword": "Scenario",
                    "line": 13,
                    "name": "Failing",
                    "steps": [
                        {
                            "keyword": "Given",
                            "line": 14,
                            "match": {"location": ""},
                            "name": "a passing step",
                            "result": {"status": "passed", "duration": OfType(int)},
                        },
                        {
                            "keyword": "And",
                            "line": 15,
                            "match": {"location": ""},
                            "name": "a failing step",
                            "result": {"error_message": OfType(str), "status": "failed", "duration": OfType(int)},
                        },
                    ],
                    "tags": [{"name": "scenario-failing-tag", "line": 12}],
                    "type": "scenario",
                },
                {
                    "description": "",
                    "keyword": "Scenario Outline",
                    "tags": [{"line": 17, "name": "scenario-outline-passing-tag"}],
                    "steps": [
                        {
                            "line": 19,
                            "match": {"location": ""},
                            "result": {"status": "passed", "duration": OfType(int)},
                            "keyword": "Given",
                            "name": "type str and value hello",
                        }
                    ],
                    "line": 18,
                    "type": "scenario",
                    "id": "test_passing_outline[str-hello]",
                    "name": "Passing outline",
                },
                {
                    "description": "",
                    "keyword": "Scenario Outline",
                    "tags": [{"line": 17, "name": "scenario-outline-passing-tag"}],
                    "steps": [
                        {
                            "line": 19,
                            "match": {"location": ""},
                            "result": {"status": "passed", "duration": OfType(int)},
                            "keyword": "Given",
                            "name": "type int and value 42",
                        }
                    ],
                    "line": 18,
                    "type": "scenario",
                    "id": "test_passing_outline[int-42]",
                    "name": "Passing outline",
                },
                {
                    "description": "",
                    "keyword": "Scenario Outline",
                    "tags": [{"line": 17, "name": "scenario-outline-passing-tag"}],
                    "steps": [
                        {
                            "line": 19,
                            "match": {"location": ""},
                            "result": {"status": "passed", "duration": OfType(int)},
                            "keyword": "Given",
                            "name": "type float and value 1.0",
                        }
                    ],
                    "line": 18,
                    "type": "scenario",
                    "id": "test_passing_outline[float-1.0]",
                    "name": "Passing outline",
                },
            ],
            "id": os.path.join("test_step_trace0", "test.feature"),
            "keyword": "Feature",
            "language": "en",
            "line": 2,
            "name": "One passing scenario, one failing scenario",
            "tags": [{"name": "feature-tag", "line": 1}],
            "uri": os.path.join(pytester.path.name, "test.feature"),
        }
    ]

    assert jsonobject == expected


def test_pytest_fail_in_step_body(pytester):
    """Test that pytest.fail() in a step body is captured as failed in the JSON output."""
    pytester.makefile(
        ".feature",
        test=textwrap.dedent(
            """
    Feature: Failing via pytest.fail in step body
        Scenario: Fail in step body
            Given a passing step
            And a step that calls pytest.fail
    """
        ),
    )
    pytester.makepyfile(
        textwrap.dedent(
            """
        import pytest
        from pytest_bdd import given, scenario

        @given('a passing step')
        def _():
            pass

        @given('a step that calls pytest.fail')
        def _():
            pytest.fail('deliberate failure')

        @scenario('test.feature', 'Fail in step body')
        def test_scenario():
            pass
    """
        )
    )
    result, jsonobject = runandparse(pytester)
    result.assert_outcomes(failed=1)

    steps = jsonobject[0]["elements"][0]["steps"]
    assert steps[0]["result"]["status"] == "passed"
    assert steps[1]["result"]["status"] == "failed"
    assert "deliberate failure" in steps[1]["result"]["error_message"]


def test_pytest_fail_in_fixture(pytester):
    """Test that pytest.fail() in a fixture used by a step is captured as failed in the JSON output."""
    pytester.makefile(
        ".feature",
        test=textwrap.dedent(
            """
    Feature: Failing via pytest.fail in fixture
        Scenario: Fail in fixture
            Given a passing step
            And a step whose fixture fails
    """
        ),
    )
    pytester.makepyfile(
        textwrap.dedent(
            """
        import pytest
        from pytest_bdd import given, scenario

        @pytest.fixture
        def failing_fixture():
            pytest.fail('fixture failure')

        @given('a passing step')
        def _():
            pass

        @given('a step whose fixture fails')
        def _(failing_fixture):
            pass

        @scenario('test.feature', 'Fail in fixture')
        def test_scenario():
            pass
    """
        )
    )
    result, jsonobject = runandparse(pytester)
    result.assert_outcomes(failed=1)

    steps = jsonobject[0]["elements"][0]["steps"]
    assert steps[0]["result"]["status"] == "passed"
    assert steps[1]["result"]["status"] == "failed"
    assert "fixture failure" in steps[1]["result"]["error_message"]


def test_pytest_skip_in_step(pytester):
    """Report the skipped step without changing the status of completed steps."""
    pytester.makefile(
        ".feature",
        test=textwrap.dedent(
            """
    Feature: Skipping during a scenario
        Scenario: Skip in first step
            Given a skipping step
            And a passing step

        Scenario: Skip after passing step
            Given a passing step
            And a skipping step

        Scenario: Skip in a step fixture
            Given a passing step
            And a step with a skipping fixture

        Scenario: Skip after all steps
            Given a passing step
    """
        ),
    )
    pytester.makepyfile(
        textwrap.dedent(
            """
        import pytest
        from pytest_bdd import given, scenario

        @pytest.fixture
        def skipping_fixture():
            pytest.skip('fixture skipped')

        @given('a passing step')
        def passing_step():
            pass

        @given('a skipping step')
        def skipping_step():
            pytest.skip('step skipped')

        @given('a step with a skipping fixture')
        def skipping_fixture_step(skipping_fixture):
            pass

        @scenario('test.feature', 'Skip in first step')
        def test_skip_first():
            pass

        @scenario('test.feature', 'Skip after passing step')
        def test_skip_after_pass():
            pass

        @scenario('test.feature', 'Skip in a step fixture')
        def test_skip_in_fixture():
            pass

        @scenario('test.feature', 'Skip after all steps')
        def test_skip_after_steps():
            pytest.skip('scenario body skipped')
    """
        )
    )
    result, jsonobject = runandparse(pytester)
    result.assert_outcomes(skipped=4)

    scenarios = {scenario["name"]: scenario for scenario in jsonobject[0]["elements"]}
    statuses = {name: [step["result"]["status"] for step in scenario["steps"]] for name, scenario in scenarios.items()}
    assert statuses == {
        "Skip in first step": ["skipped"],
        "Skip after passing step": ["passed", "skipped"],
        "Skip in a step fixture": ["passed", "skipped"],
        "Skip after all steps": ["passed"],
    }
