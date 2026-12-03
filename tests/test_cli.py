from __future__ import annotations

import subprocess
from pathlib import Path

from src.cli import collect_git_diff, infer_tests_status, labels_for, main


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)


def _make_repo(tmp_path: Path) -> Path:
    repo = tmp_path
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "init")
    _git(repo, "checkout", "-b", "feature")
    (repo / "app.py").write_text("x = 2\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "change")
    return repo


def test_collect_git_diff(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    diff, files = collect_git_diff("main", "HEAD", cwd=repo)

    assert files == ["app.py"]
    assert "+x = 2" in diff


def test_labels_for() -> None:
    assert labels_for("APPROVED") == ["ai-approved"]
    assert labels_for("CHANGES_REQUESTED") == ["changes-requested"]


def test_infer_tests_status(tmp_path: Path) -> None:
    passing = tmp_path / "pass.log"
    passing.write_text("3 passed in 0.12s", encoding="utf-8")
    assert infer_tests_status(str(passing))[0] is True

    failing = tmp_path / "fail.log"
    failing.write_text("1 failed, 2 passed", encoding="utf-8")
    assert infer_tests_status(str(failing))[0] is False

    assert infer_tests_status(None) == (None, None)
    assert infer_tests_status(str(tmp_path / "missing.log")) == (None, None)


def test_main_review_local_no_changes(tmp_path: Path, capsys) -> None:
    repo = _make_repo(tmp_path)
    code = main(["review-local", "--base", "HEAD", "--head", "HEAD", "--cwd", str(repo)])
    assert code == 0
    assert "No changes" in capsys.readouterr().out


def test_main_reports_errors(capsys) -> None:
    code = main(["review-local", "--base", "does-not-exist", "--head", "HEAD", "--cwd", "."])
    assert code == 2
    assert "error:" in capsys.readouterr().err
