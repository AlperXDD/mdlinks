# mdlinks

[![CI](https://github.com/AlperXDD/mdlinks/actions/workflows/ci.yml/badge.svg)](https://github.com/AlperXDD/mdlinks/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-0-success)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
![License](https://img.shields.io/badge/license-MIT-blue)

Find broken links in your docs before your readers do. `mdlinks` scans Markdown files for relative
links and `#anchors` and checks them against the files and headings that actually exist — fully
offline, so it's fast enough for a pre-commit hook.

```text
$ mdlinks
README.md:5:22: docs/nope.md (file not found)
README.md:6:25: docs/guide.md#deploy (no heading '#deploy')
docs/api.md:14:3: #paramters (no heading '#paramters')
3 broken link(s) in 12 files
```

When a link is close to something that exists, it tells you what you probably meant, and
`--orphans` finds pages nothing links to:

```text
$ mdlinks --orphans
README.md:3:18: docs/gide.md (file not found; did you mean docs/guide.md?)
README.md:4:15: docs/guide.md#paramters (no heading '#paramters'; did you mean docs/guide.md#parameters?)
docs/setup-2023.md: orphan (not linked from any other Markdown file)
2 broken link(s) in 3 files, 1 orphan(s)
```

## What it checks

- Inline links and images: `[text](path.md)`, `![alt](img.png)`, with titles in any quote
  style and balanced parentheses (`file_(v2).md`, Wikipedia URLs)
- Reference definitions: `[id]: path.md`, and uses like `[text][id]` / `[id][]` whose label
  is never defined
- Heading anchors using GitHub's slug rules, for `# ATX` and underlined (setext) headings,
  including duplicates (`#usage-1`) and non-ASCII text
- `<a name="...">` / `id="..."` HTML anchors
- HTML `href` and `src` attributes: `<img src="docs/logo.png">`, `<a href="guide.md">`
- Wrong letter case: `docs/guide.md` when the file is `docs/Guide.md` opens fine on Windows
  and macOS but is a 404 on GitHub and Linux, so it's reported everywhere
- Root-relative links (`/docs/x.md`) against `--root`
- Links that escape the project directory

It skips fenced and indented code blocks, inline code, HTML comments and external URLs
(`http`, `https`, `mailto`, …).
Both `.md` and `.markdown` files are scanned.

```text
$ mdlinks --orphans
README.md:2:61: missing.md (file not found)
README.md:2:82: [nope] (reference has no definition)
old.markdown: orphan (not linked from any other Markdown file)
2 broken link(s) in 4 files, 1 orphan(s)
```

A README with a centered logo, a commented-out link and a link written on Windows:

```text
$ mdlinks
README.md:9:13: docs/guide.md (wrong letter case; did you mean docs/Guide.md?)
README.md:11:29: docs/logo.png (file not found)
README.md:12:10: docs/missing.md (file not found)
3 broken link(s) in 2 files
```

With `--orphans` it also lists Markdown files that no other scanned file links to. Files people
open directly — `README`, `index`, `CHANGELOG`, `CONTRIBUTING`, `LICENSE`, `CODE_OF_CONDUCT`,
`SECURITY` — are never orphans. Orphans fail the run (exit `1`) and show up as warnings with
`--format github`.

## Usage

```bash
mdlinks                      # whole project
mdlinks README.md docs/      # specific files/dirs
mdlinks --exclude vendor     # skip extra directories
```

`.git`, `node_modules`, virtualenvs, `dist` and `build` are skipped by default.
Exit codes: `0` clean, `1` broken links found, `2` no Markdown files.

### Output formats

`--format text` (default), `--format json` for scripts, and `--format github`, which prints
[workflow annotations](https://docs.github.com/actions/reference/workflow-commands-for-github-actions)
so every broken link shows up on the exact line of the pull request diff.

## GitHub Action

```yaml
# .github/workflows/docs.yml
name: Docs
on: [push, pull_request]
jobs:
  links:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: AlperXDD/mdlinks@v0.5.0
        with:
          paths: README.md docs
          exclude: vendor
```

## pre-commit

```yaml
- repo: https://github.com/AlperXDD/mdlinks
  rev: v0.5.0
  hooks:
    - id: mdlinks
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
