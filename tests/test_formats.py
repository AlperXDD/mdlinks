import io
import json

from mdlinks.cli import main


def _docs(tmp_path):
    (tmp_path / "README.md").write_text(
        "# Title\n\nSee [guide](guide.md) and [top](#title).\n", encoding="utf-8"
    )
    return tmp_path


def test_json_output(tmp_path):
    root = _docs(tmp_path)
    out = io.StringIO()
    assert main([str(root), "--root", str(root), "-f", "json"], out=out) == 1
    data = json.loads(out.getvalue())
    assert data["files"] == 1
    assert data["broken"] == [
        {
            "file": "README.md",
            "line": 3,
            "column": 13,
            "target": "guide.md",
            "reason": "file not found",
            "suggestion": None,
        }
    ]


def test_github_annotations(tmp_path):
    root = _docs(tmp_path)
    out = io.StringIO()
    main([str(root), "--root", str(root), "-f", "github"], out=out)
    first = out.getvalue().splitlines()[0]
    assert first == "::error file=README.md,line=3,col=13,title=Broken link::guide.md (file not found)"


def test_clean_docs_exit_zero(tmp_path):
    (tmp_path / "a.md").write_text("# A\n[self](#a)\n", encoding="utf-8")
    assert main([str(tmp_path), "--root", str(tmp_path), "-f", "json"], out=io.StringIO()) == 0
