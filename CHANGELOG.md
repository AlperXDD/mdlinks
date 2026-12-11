# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.4.0] - 2026-12-12

### Added
- Reference-style links (`[text][label]`, `[label][]`) whose label has no definition are
  reported as broken.
- `.markdown` files are scanned alongside `.md`.

### Fixed
- Underlined (setext) headings weren't anchors, so `#install` pointing at `Install` + `=====`
  was reported broken.
- Destinations with parentheses were cut at the first `)`: `file_(v2).md` became
  `file_(v2` and was reported missing.
- Links with a single-quoted or parenthesised title (`[a](x.md 'title')`) were skipped
  entirely, so a broken one passed.

## [0.3.0] - 2026-12-11

### Added
- "Did you mean" suggestions for missing files (close names in the same folder) and missing
  heading anchors; also in JSON (`suggestion`) and GitHub annotations.
- `--orphans` reports Markdown files no other file links to (README, CHANGELOG and other entry
  points excluded); they fail the run and are warnings in `--format github`.

## [0.2.0] - 2026-12-10

### Added
- `--format json` for machine-readable output.
- `--format github` to emit GitHub Actions annotations, so problems show up inline on pull requests.
- Composite GitHub Action (`action.yml`) and a pre-commit hook definition.
- CI on Linux, Windows and macOS for Python 3.10–3.13.

## [0.1.0]

### Added
- First release.
