import io
import json

import pytest

from mdlinks.cli import main


@pytest.fixture
def docs(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text(
        "# Guide\n\n## Parameters\n\n## Deploy to Fly\n", encoding="utf-8"
    )
    (tmp_path / "docs" / "old-notes.md").write_text("# Old\n", encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text("# Changes\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(
        "# App\n\n"
        "[a](docs/gide.md)\n"
        "[b](docs/guide.md#paramters)\n"
        "[c](docs/gide.md#deploy-to-fly)\n"
        "[d](docs/zzz.md)\n"
        "[e](#app)\n",
        encoding="utf-8",
    )
    return tmp_path


def run(root, *extra):
    out = io.StringIO()
    code = main([str(root), "--root", str(root), *extra], out=out)
    return code, out.getvalue().splitlines()


def test_suggestions_for_files_and_anchors(docs):
    code, lines = run(docs)
    assert code == 1
    assert lines[:4] == [
        "README.md:3:5: docs/gide.md (file not found; did you mean docs/guide.md?)",
        "README.md:4:5: docs/guide.md#paramters (no heading '#paramters'; "
        "did you mean docs/guide.md#parameters?)",
        "README.md:5:5: docs/gide.md#deploy-to-fly (file not found; "
        "did you mean docs/guide.md#deploy-to-fly?)",
        "README.md:6:5: docs/zzz.md (file not found)",
    ]


def test_same_file_anchor_suggestion(tmp_path):
    (tmp_path / "a.md").write_text("# Installation\n\nsee [x](#instalation)\n", encoding="utf-8")
    _, lines = run(tmp_path)
    assert lines[0].endswith("(no heading '#instalation'; did you mean #installation?)")


def test_orphans_reported_only_on_request(docs):
    _, lines = run(docs)
    assert not any("orphan" in line for line in lines)
    _, lines = run(docs, "--orphans")
    assert "docs/old-notes.md: orphan (not linked from any other Markdown file)" in lines
    assert [line for line in lines if "orphan (" in line] == [
        "docs/old-notes.md: orphan (not linked from any other Markdown file)"
    ]
    assert lines[-1] == "4 broken link(s) in 4 files, 1 orphan(s)"


def test_orphans_alone_fail_the_run(tmp_path):
    (tmp_path / "README.md").write_text("# R\n[g](guide.md)\n", encoding="utf-8")
    (tmp_path / "guide.md").write_text("# G\n", encoding="utf-8")
    (tmp_path / "lost.md").write_text("# L\n", encoding="utf-8")
    assert run(tmp_path)[0] == 0
    assert run(tmp_path, "--orphans")[0] == 1


def test_json_and_github_formats(docs):
    _, lines = run(docs, "--orphans", "-f", "json")
    data = json.loads("\n".join(lines))
    assert data["orphans"] == ["docs/old-notes.md"]
    assert data["broken"][0]["suggestion"] == "docs/guide.md"
    _, lines = run(docs, "--orphans", "-f", "github")
    assert any(line.startswith("::warning file=docs/old-notes.md,title=Orphan page::") for line in lines)
    assert any("did you mean docs/guide.md#parameters?" in line for line in lines)
