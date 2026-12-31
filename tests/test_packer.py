import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from context_budget.cli import main
from context_budget.ignore import IgnoreRules
from context_budget.packer import (collect, estimate_tokens, pack,
                                   render_manifest, render_markdown)

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "sample-repo")


def test_estimate_tokens():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("a" * 400) == 100


def test_ignore_rules():
    rules = IgnoreRules(["*.log", "build/", "/root-only.txt",
                         "docs/*.tmp", "!keep.log"])
    assert rules.is_ignored("debug.log")
    assert rules.is_ignored("src/debug.log")
    assert not rules.is_ignored("keep.log")
    assert rules.is_ignored("build", is_dir=True)
    assert rules.is_ignored("build/out.js")
    assert rules.is_ignored("root-only.txt")
    assert not rules.is_ignored("sub/root-only.txt")
    assert rules.is_ignored("docs/x.tmp")
    assert not rules.is_ignored("docs/deep/x.tmp")
    assert not rules.is_ignored("src/main.py")


def test_collect_skips_junk():
    candidates, dropped = collect(FIXTURE)
    paths = {c["path"] for c in candidates}
    assert "README.md" in paths
    assert "src/main.py" in paths
    assert "debug.log" not in paths
    assert "docs-draft.md" not in paths
    assert "package-lock.json" not in paths
    assert not any("node_modules" in p for p in paths)
    reasons = {d["path"]: d["reason"] for d in dropped}
    assert reasons["package-lock.json"] == "lockfile"
    assert "node_modules/" in reasons


def test_ranking_readme_manifest_entry_first():
    result = pack(FIXTURE, budget=100000)
    order = [e["path"] for e in result["selected"]]
    assert order[0] == "README.md"
    assert order.index("pyproject.toml") < order.index("src/util.py")
    assert order.index("src/main.py") < order.index("src/util.py")


def test_budget_selection_and_dropped_reasons():
    full = pack(FIXTURE, budget=100000)
    readme_tokens = next(e["tokens"] for e in full["selected"]
                         if e["path"] == "README.md")
    tight = pack(FIXTURE, budget=readme_tokens)
    assert [e["path"] for e in tight["selected"]] == ["README.md"]
    assert tight["used_tokens"] <= readme_tokens
    over = [d for d in tight["dropped"] if "over budget" in d["reason"]]
    assert over and all("tokens" in d for d in over)


def test_renderers():
    result = pack(FIXTURE, budget=100000)
    bundle = render_markdown(result)
    assert "# Context bundle" in bundle
    assert "## README.md" in bundle
    assert "## Dropped" in bundle
    manifest = render_manifest(result)
    assert manifest["used_tokens"] == sum(
        e["tokens"] for e in manifest["selected"])
    assert all("tokens" in e for e in manifest["selected"])
    assert manifest["dropped"]


def test_cli_globs_filter_before_budget_selection(capsys):
    assert main([FIXTURE, "--json", "--include", "src/**/*.py",
                 "--include", "*.md", "--exclude", "README.md",
                 "--exclude", "util.py"]) == 0
    manifest = json.loads(capsys.readouterr().out)
    assert [f["path"] for f in manifest["selected"]] == [
        "src/main.py", "src/nested/guide.md", "src/nested/demo.py"]
    dropped = {d["path"]: d["reason"] for d in manifest["dropped"]}
    assert dropped["README.md"] == "excluded by --exclude"
    assert dropped["src/util.py"] == "excluded by --exclude"
    assert dropped["pyproject.toml"] == "not matched by --include"
    assert dropped["docs-draft.md"] == "ignored by .gitignore/.contextignore"


def test_globs_keep_the_existing_budget_and_ignore_rules():
    tokens = next(f["tokens"] for f in collect(FIXTURE)[0]
                  if f["path"] == "src/main.py")
    result = pack(FIXTURE, tokens, include=["*.py", "*.json"],
                  exclude=["src/nested/"])
    assert [f["path"] for f in result["selected"]] == ["src/main.py"]
    assert result["used_tokens"] == tokens
    dropped = {d["path"]: d["reason"] for d in result["dropped"]}
    assert dropped["src/util.py"].startswith("over budget")
    assert dropped["package-lock.json"] == "lockfile"
    assert dropped["src/nested/"] == "excluded by --exclude"


@pytest.mark.parametrize("flag", ["--include", "--exclude"])
@pytest.mark.parametrize("pattern", ["", "   ", "# comment", "!*.md", "/", "[z-a]"])
def test_invalid_filter_reports_the_option(flag, pattern, capsys):
    with pytest.raises(SystemExit) as error:
        main([FIXTURE, flag, pattern])
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert f"invalid {flag} glob" in captured.err
