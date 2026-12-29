"""Test code generation command."""

from __future__ import annotations

import os
import sys
import textwrap

import pytest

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


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize(
    ["encoding", "declaration", "name"],
    [
        ("utf-8", "", "تسجيل الدخول"),
        ("utf-8-sig", "", "تسجيل الدخول"),
        ("latin-1", "# -*- coding: latin-1 -*-\n", "Entrée"),
    ],
)
def test_migrate_keeps_encoding_and_newlines(pytester, encoding, declaration, name, newline):
    """The locale and the platform should not affect how a file is migrated."""
    path = pytester.path / "test_foo.py"
    before = f"{declaration}from pytest_bdd import scenario\n\ntest_foo = scenario('foo.feature', '{name}')\n"
    after = (
        f"{declaration}from pytest_bdd import scenario\n\n"
        f"@scenario('foo.feature', '{name}')\ndef test_foo():\n    pass\n"
    )
    path.write_bytes(before.replace("\n", newline).encode(encoding))

    migrate_tests_in_file(str(path))

    assert path.read_bytes() == after.replace("\n", newline).encode(encoding)


def test_migrate_skips_undecodable_files(pytester, monkeypatch, capsys):
    """A file that is not valid Python should not stop the migration of the others."""
    pytester.path.joinpath("test_a.py").write_bytes(b"# \xe9\n")
    valid = pytester.path / "test_b.py"
    valid.write_text("test_foo = scenario('foo.feature', 'Foo')\n", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["", "migrate", str(pytester.path)])
    main()

    out, _ = capsys.readouterr()
    assert f"skipped: {pytester.path / 'test_a.py'}" in out
    assert f"migrated: {valid}" in out
