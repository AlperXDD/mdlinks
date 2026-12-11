from pathlib import Path

from mdlinks.check import check_file
from mdlinks.cli import main
from mdlinks.extract import extract_anchors, extract_links


def targets(text):
    return [link.target for link in extract_links(text)]


def test_links_in_html_comments_are_ignored():
    text = "<!-- [a](one.md) --> [b](two.md)\n<!--\n[c](three.md)\n-->\n[d](four.md)"
    assert targets(text) == ["two.md", "four.md"]


def test_headings_in_comments_are_not_anchors():
    assert extract_anchors("<!--\n# Hidden\n-->\n# Shown") == {"shown"}


def test_indented_code_block_is_skipped_but_list_continuation_is_not():
    text = "Intro\n\n    [code](a.md)\n\n- item\n\n    [more](b.md)\n\nAfter\n\n    [code](c.md)"
    assert targets(text) == ["b.md"]


def test_html_src_and_href():
    text = '<p><img src="img/logo.png" width="80"></p>\n<a href="docs/x.md#top">x</a> <a href="#">top</a>'
    links = extract_links(text)
    assert [(link.target, link.line, link.col) for link in links] == [
        ("img/logo.png", 1, 14),
        ("docs/x.md#top", 2, 10),
        ("#", 2, 40),
    ]


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_wrong_letter_case_is_broken_everywhere(tmp_path):
    write(tmp_path / "docs" / "Guide.md", "# Setup\n")
    readme = write(
        tmp_path / "README.md", "[g](docs/guide.md#setup) [ok](docs/Guide.md) [r](/DOCS/Guide.md)\n"
    )
    problems = check_file(readme, tmp_path.resolve())
    assert [(p.link.target, p.reason, p.suggestion) for p in problems] == [
        ("docs/guide.md#setup", "wrong letter case", "docs/Guide.md#setup"),
        ("/DOCS/Guide.md", "wrong letter case", "/docs/Guide.md"),
    ]


def test_broken_html_image_fails_the_run(tmp_path, monkeypatch, capsys):
    write(tmp_path / "README.md", '<img src="assets/logo.png" alt="logo">\n')
    monkeypatch.chdir(tmp_path)
    assert main([]) == 1
    assert "README.md:1:11: assets/logo.png (file not found)" in capsys.readouterr().out
