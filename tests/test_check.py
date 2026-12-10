import io
import os

import pytest

from mdlinks.check import check_file, is_external
from mdlinks.cli import main


@pytest.fixture
def project(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "README.md").write_text(
        "# Project\n\n"
        "- [guide](docs/guide.md)\n"
        "- [install section](docs/guide.md#install)\n"
        "- [missing file](docs/nope.md)\n"
        "- [missing anchor](docs/guide.md#deploy)\n"
        "- [self](#project)\n"
        "- [bad self](#nothing)\n"
        "- [site](https://example.com/x.md)\n"
        "- [root link](/docs/guide.md)\n"
        "- [encoded](docs/my%20notes.md)\n",
        encoding="utf-8",
    )
    (tmp_path / "docs" / "guide.md").write_text(
        "# Guide\n## Install\n[back](../README.md#project)\n", encoding="utf-8"
    )
    (tmp_path / "docs" / "my notes.md").write_text("notes\n", encoding="utf-8")
    return tmp_path


def test_check_file_reports_only_broken(project):
    broken = check_file(project / "README.md", project.resolve())
    got = sorted((b.link.target, b.reason) for b in broken)
    assert got == [
        ("#nothing", "no heading '#nothing'"),
        ("docs/guide.md#deploy", "no heading '#deploy'"),
        ("docs/nope.md", "file not found"),
    ]


def test_links_outside_root_are_flagged(project, tmp_path_factory):
    outside = tmp_path_factory.mktemp("elsewhere")
    (outside / "x.md").write_text("x", encoding="utf-8")
    page = project / "docs" / "escape.md"
    rel = os.path.relpath(outside / "x.md", page.parent).replace("\\", "/")
    page.write_text(f"[out]({rel})\n", encoding="utf-8")
    (b,) = check_file(page, project.resolve())
    assert b.reason == "points outside the project"


@pytest.mark.parametrize("target", ["https://a.b", "mailto:x@y.z", "//cdn.example.com/a.js", "HTTP://A"])
def test_external(target):
    assert is_external(target)


def test_cli_output_and_exit_code(project):
    out = io.StringIO()
    code = main([str(project), "--root", str(project)], out=out)
    text = out.getvalue()
    assert code == 1
    assert "README.md:5:" in text and "docs/nope.md (file not found)" in text
    assert text.strip().endswith("3 broken link(s) in 3 files")


def test_cli_clean_and_empty(tmp_path):
    (tmp_path / "a.md").write_text("# A\n[me](#a)\n", encoding="utf-8")
    assert main([str(tmp_path), "--root", str(tmp_path)], out=io.StringIO()) == 0
    empty = tmp_path / "empty"
    empty.mkdir()
    assert main([str(empty)], out=io.StringIO()) == 2
