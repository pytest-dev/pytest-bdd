% if features:
% if features[0].name:
"""${ features[0].name } feature tests."""
% else:
${repr(feature_path(features[0]) + " feature tests.")}
% endif

from pytest_bdd import (
    given,
    scenario,
    then,
    when,
)


% endif
% for scenario in sorted(scenarios, key=lambda scenario: scenario.name):
@scenario(${repr(feature_path(scenario.feature))}, ${ make_string_literal(scenario.name)})
def test_${ make_python_name(scenario.name)}():
    ${make_python_docstring(scenario.name)}


% endfor
% for step in steps:
@${step.type}(${ make_string_literal(step.name)})
def _():
    ${make_python_docstring(step.name)}
    raise NotImplementedError
% if not loop.last:


% endif
% endfor
