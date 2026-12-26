"""Code generation and assertion tests."""

from __future__ import annotations

import itertools
import textwrap

from pytest_bdd.scenario import get_python_name_generator


def test_python_name_generator():
    """Test python name generator function."""
    assert list(itertools.islice(get_python_name_generator("Some name"), 3)) == [
        "test_some_name",
        "test_some_name_1",
        "test_some_name_2",
    ]


def test_generate_missing(pytester):
    """Test generate missing command."""
    pytester.makefile(
        ".feature",
        generation=textwrap.dedent(
            """\
            Feature: Missing code generation

                Background:
                    Given I have a foobar

                Scenario: Scenario tests which are already bound to the tests stay as is
                    Given I have a bar


                Scenario: Code is generated for scenarios which are not bound to any tests
                    Given I have a bar


                Scenario: Code is generated for scenario steps which are not yet defined(implemented)
                    Given I have a custom bar
            """
        ),
    )

    pytester.makepyfile(
        textwrap.dedent(
            """\
        import functools

        from pytest_bdd import scenario, given

        scenario = functools.partial(scenario, "generation.feature")

        @given("I have a bar")
        def _():
            return "bar"

        @scenario("Scenario tests which are already bound to the tests stay as is")
        def test_foo():
            pass

        @scenario("Code is generated for scenario steps which are not yet defined(implemented)")
        def test_missing_steps():
            pass
        """
        )
    )

    result = pytester.runpytest("--generate-missing", "--feature", "generation.feature")
    result.assert_outcomes(passed=0, failed=0, errors=0)
    assert not result.stderr.str()
    assert result.ret == 0

    result.stdout.fnmatch_lines(
        ['Scenario "Code is generated for scenarios which are not bound to any tests" is not bound to any test *']
    )

    result.stdout.fnmatch_lines(
        [
            (
                'Step Given "I have a custom bar" is not defined in the scenario '
                '"Code is generated for scenario steps which are not yet defined(implemented)" *'
            )
        ]
    )

    result.stdout.fnmatch_lines(['Background step Given "I have a foobar" is not defined*'])

    result.stdout.fnmatch_lines(["Please place the code above to the test file(s):"])


def test_generate_missing_with_step_parsers(pytester):
    """Test that step parsers are correctly discovered and won't be part of the missing steps."""
    pytester.makefile(
        ".feature",
        generation=textwrap.dedent(
            """\
            Feature: Missing code generation with step parsers

                Scenario: Step parsers are correctly discovered
                    Given I use the string parser without parameter
                    And I use parsers.parse with parameter 1
                    And I use parsers.re with parameter 2
                    And I use parsers.cfparse with parameter 3
            """
        ),
    )

    pytester.makepyfile(
        textwrap.dedent(
            """\
        import functools

        from pytest_bdd import scenarios, given, parsers

        scenarios("generation.feature")

        @given("I use the string parser without parameter")
        def _():
            return None

        @given(parsers.parse("I use parsers.parse with parameter {param}"))
        def _(param):
            return param

        @given(parsers.re(r"^I use parsers.re with parameter (?P<param>.*?)$"))
        def _(param):
            return param

        @given(parsers.cfparse("I use parsers.cfparse with parameter {param:d}"))
        def _(param):
            return param
        """
        )
    )

    result = pytester.runpytest("--generate-missing", "--feature", "generation.feature")
    result.assert_outcomes(passed=0, failed=0, errors=0)
    assert not result.stderr.str()
    assert result.ret == 0

    output = str(result.stdout)

    assert "I use the string parser" not in output
    assert "I use parsers.parse" not in output
    assert "I use parsers.re" not in output
    assert "I use parsers.cfparse" not in output


def test_generate_missing_escapes_feature_name_docstring(pytester):
    """Feature names containing triple quotes or backslashes cannot break out of the module docstring."""
    import ast

    marker = pytester.path / "pwned.txt"
    payload = f'Safe"""; import pathlib; pathlib.Path({str(marker)!r}).write_text("x"); """\\u'
    pytester.makefile(
        ".feature",
        injection=textwrap.dedent(
            f"""\
            Feature: {payload}

                Scenario: Sample scenario
                    Given a step
            """
        ),
    )

    result = pytester.runpytest("--generate-missing", "--feature", "injection.feature")
    result.assert_outcomes(passed=0, failed=0, errors=0)
    assert result.ret == 0

    output = result.stdout.str()
    generated = output.split("Please place the code above to the test file(s):\n\n", 1)[1]
    generated = generated.split("\n\n====", 1)[0]
    module = ast.parse(generated)
    assert isinstance(module.body[0], ast.Expr)
    assert isinstance(module.body[0].value, ast.Constant)
    assert isinstance(module.body[0].value.value, str)
    assert module.body[0].value.value == f"{payload} feature tests."
    assert not marker.exists()

    # Collecting the generated module must not execute code from the feature name.
    pytester.makepyfile(test_generated=generated)
    collected = pytester.runpytest("--collect-only", "test_generated.py")
    assert collected.ret == 0
    assert not marker.exists()
