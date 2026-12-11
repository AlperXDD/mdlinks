import io
from pathlib import Path

from mdlinks.check import check_file, find_markdown
from mdlinks.cli import main
from mdlinks.extract import extract_anchors, extract_links, undefined_references


def targets(text):
    return [link.target for link in extract_links(text)]


def test_parentheses_in_destinations_balance():
    assert targets("[v2](file_(v2).md) and [w](https://en.wikipedia.org/wiki/Set_(mathematics))") == [
        "file_(v2).md",
        "https://en.wikipedia.org/wiki/Set_(mathematics)",
    ]


def test_titles_in_any_quote_style():
    assert targets("[a](a.md 'one') [b](b.md \"two\") [c](c.md (three))") == ["a.md", "b.md", "c.md"]


def test_angle_bracket_destination_with_spaces():
    assert targets("[n](<my notes.md>)") == ["my notes.md"]


def test_unbalanced_paren_ends_destination():
    assert targets("(see [x](x.md))") == ["x.md"]


def test_setext_headings_are_anchors():
    anchors = extract_anchors("Install\n=======\n\nSome text\nUsage\n-----\n\n---\n")
    assert {"install", "usage"} <= anchors
    assert "some-text" not in anchors


def test_horizontal_rule_after_blank_line_is_not_a_heading():
    assert extract_anchors("Text\n\n---\n") == set()


def test_undefined_reference_labels():
    text = "[ok][Guide] [also ok][] [bad][missing]\n\n[guide]: g.md\n[also ok]: a.md\n"
    assert [(r.target, r.line) for r in undefined_references(text)] == [("[missing]", 1)]


def test_references_inside_code_are_ignored():
    assert undefined_references("`[x][y]`\n\n```\n[a][b]\n```\n") == []


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_check_file_reports_in_line_order(tmp_path):
    write(tmp_path, "guide.md", "Install\n=======\n")
    write(tmp_path, "file_(v2).md", "# v2\n")
    readme = write(
        tmp_path,
        "README.md",
        "[i](guide.md#install) [v](file_(v2).md) [g](gone.md 'x') [r][nope]\n",
    )
    problems = check_file(readme, tmp_path.resolve())
    assert [(p.link.target, p.reason) for p in problems] == [
        ("gone.md", "file not found"),
        ("[nope]", "reference has no definition"),
    ]


def test_markdown_extension_is_scanned(tmp_path):
    write(tmp_path, "notes.markdown", "# n\n")
    write(tmp_path, "README.md", "# r\n")
    assert sorted(p.name for p in find_markdown([tmp_path], set())) == ["README.md", "notes.markdown"]


def test_cli_json_includes_reference_problems(tmp_path, monkeypatch):
    write(tmp_path, "README.md", "[a][b]\n")
    monkeypatch.chdir(tmp_path)
    out = io.StringIO()
    assert main(["--format", "json"], out=out) == 1
    assert '"reason": "reference has no definition"' in out.getvalue()
    assert Path("README.md").exists()
