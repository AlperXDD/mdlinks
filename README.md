# mdlinks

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

## What it checks

- Inline links and images: `[text](path.md)`, `![alt](img.png)`
- Reference definitions: `[id]: path.md`
- Heading anchors using GitHub's slug rules, including duplicate headings (`#usage-1`) and
  non-ASCII text
- `<a name="...">` / `id="..."` HTML anchors
- Root-relative links (`/docs/x.md`) against `--root`
- Links that escape the project directory

It skips fenced code blocks, inline code and external URLs (`http`, `https`, `mailto`, …).

## Usage

```bash
mdlinks                      # whole project
mdlinks README.md docs/      # specific files/dirs
mdlinks --exclude vendor     # skip extra directories
```

`.git`, `node_modules`, virtualenvs, `dist` and `build` are skipped by default.
Exit codes: `0` clean, `1` broken links found, `2` no Markdown files.

### pre-commit

```yaml
- repo: local
  hooks:
    - id: mdlinks
      name: mdlinks
      entry: mdlinks
      language: python
      pass_filenames: false
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
