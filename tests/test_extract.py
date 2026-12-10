from mdlinks.extract import extract_anchors, extract_links, slugify


def targets(text):
    return [link.target for link in extract_links(text)]


def test_inline_image_and_reference_links():
    text = 'See [docs](docs/a.md "title"), ![logo](img/logo.png) and [ref].\n\n[ref]: <other.md#x>\n'
    assert targets(text) == ["docs/a.md", "img/logo.png", "other.md#x"]


def test_line_and_column():
    (link,) = extract_links("intro\n  [x](y.md)\n")
    assert (link.line, link.col) == (2, 7)


def test_code_is_ignored():
    text = "`[no](inline.md)`\n```md\n[no](fenced.md)\n```\n~~~\n[no](tilde.md)\n~~~\n[yes](real.md)\n"
    assert targets(text) == ["real.md"]


def test_escaped_bracket_in_label():
    assert targets(r"[a \] b](x.md)") == ["x.md"]


def test_slugify_matches_github():
    assert slugify("Getting Started") == "getting-started"
    assert slugify("API: `parse()` & friends!") == "api-parse--friends"
    assert slugify("Türkçe Başlık") == "türkçe-başlık"
    assert slugify("Use [the CLI](cli.md)") == "use-the-cli"
    assert slugify("snake_case_name") == "snake_case_name"


def test_duplicate_headings_get_suffixes():
    anchors = extract_anchors("# Usage\n## Usage\n### Usage ###\n")
    assert anchors == {"usage", "usage-1", "usage-2"}


def test_html_anchors_and_fenced_headings():
    anchors = extract_anchors('<a name="custom"></a>\n```\n# not a heading\n```\n# Real\n')
    assert anchors == {"custom", "real"}
