"""Test code generation command."""

from __future__ import annotations

import os
import sys
import textwrap

from pytest_bdd.scripts import main, migrate_tests_in_file

PATH = os.path.dirname(__file__)


def test_migrate(monkeypatch, capsys, pytester):
    """Test if the code is migrated by a given file mask."""
    tests = pytester.mkpydir("tests")

    tests.joinpath("test_foo.py").write_text(
        textwrap.dedent(
            '''
        """Foo bar tests."""
        from pytest_bdd import scenario

        test_foo = scenario('foo_bar.feature', 'Foo bar')
    '''
        )
    )

    monkeypatch.setattr(sys, "argv", ["", "migrate", str(tests)])
    main()
    out, _ = capsys.readouterr()
    out = "\n".join(sorted(out.splitlines()))
    expected = textwrap.dedent(
        """
    migrated: {0}/test_foo.py
    skipped: {0}/__init__.py""".format(str(tests))[1:]
    )
    assert out == expected
    assert tests.joinpath("test_foo.py").read_text() == textwrap.dedent(
        '''
    """Foo bar tests."""
    from pytest_bdd import scenario

    @scenario('foo_bar.feature', 'Foo bar')
    def test_foo():
        pass
    '''
    )


def test_migrate_non_ascii(pytester):
    """The locale should not affect how a file is migrated."""
    path = pytester.path / "test_foo.py"
    path.write_text("test_foo = scenario('foo.feature', 'فتح الملف')\n", encoding="utf-8")

    migrate_tests_in_file(str(path))

    assert path.read_text(encoding="utf-8") == ("\n@scenario('foo.feature', 'فتح الملف')\ndef test_foo():\n    pass\n")
