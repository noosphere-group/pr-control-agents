"""Command line entry points: local pre-review and GitHub PR review."""

from __future__ import annotations

import argparse
import asyncio
import subprocess
import sys
from pathlib import Path

from src.config import get_settings
from src.graph.workflow import run_review
from src.integrations.github_client import GitHubClient
from src.models.schemas import Verdict
from src.reporting import render_terminal_summary


def collect_git_diff(
    base: str = "main",
    head: str = "HEAD",
    cwd: str | Path | None = None,
) -> tuple[str, list[str]]:
    """Return ``(unified_diff, changed_files)`` for ``base...head``."""

    def _run(args: list[str]) -> str:
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or f"git failed: {' '.join(args)}")
        return result.stdout

    diff = _run(["git", "diff", f"{base}...{head}"])
    names = _run(["git", "diff", "--name-only", f"{base}...{head}"])
    changed = [line.strip() for line in names.splitlines() if line.strip()]
    return diff, changed


def labels_for(verdict: str) -> list[str]:
    if verdict == Verdict.APPROVED.value:
        return ["ai-approved"]
    return ["changes-requested"]


def infer_tests_status(tests_file: str | None) -> tuple[bool | None, str | None]:
    if not tests_file:
        return None, None
    path = Path(tests_file)
    if not path.exists():
        return None, None
    text = path.read_text(encoding="utf-8", errors="replace")
    lowered = text.lower()
    if " failed" in lowered or "error" in lowered or "no tests ran" in lowered:
        return False, text[-4000:]
    if " passed" in lowered:
        return True, text[-4000:]
    return None, text[-4000:]


def _exit_code(verdict: str) -> int:
    return 0 if verdict == Verdict.APPROVED.value else 1


def _print_result(state: dict) -> None:
    verdict = Verdict(state["final_verdict"])
    print(render_terminal_summary(verdict, state["comment_markdown"]))


def cmd_review_local(args: argparse.Namespace) -> int:
    diff, changed = collect_git_diff(args.base, args.head, cwd=args.cwd)
    if not diff.strip():
        print(f"No changes between {args.base} and {args.head}.")
        return 0
    state = run_review(diff, changed)
    _print_result(state)
    return _exit_code(state["final_verdict"])


def cmd_review_pr(args: argparse.Namespace) -> int:
    settings = get_settings()
    passed, summary = infer_tests_status(args.tests_file)

    async def _run() -> dict:
        async with GitHubClient(settings.github_token, settings.github_api_url) as gh:
            pr_diff = await gh.get_pr_diff(args.repo, args.pr)
            state = run_review(
                pr_diff.combined_diff(),
                pr_diff.file_paths(),
                tests_passed=passed,
                tests_summary=summary,
            )
            if not args.dry_run:
                await gh.post_pr_comment(args.repo, args.pr, state["comment_markdown"])
                await gh.set_pr_labels(args.repo, args.pr, labels_for(state["final_verdict"]))
            return state

    state = asyncio.run(_run())
    _print_result(state)
    return _exit_code(state["final_verdict"])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pr-control-agents")
    sub = parser.add_subparsers(dest="command", required=True)

    local = sub.add_parser("review-local", help="Review the local git diff before pushing.")
    local.add_argument("--base", default="main")
    local.add_argument("--head", default="HEAD")
    local.add_argument("--cwd", default=None)
    local.set_defaults(func=cmd_review_local)

    pr = sub.add_parser("review-pr", help="Review a GitHub pull request and post a comment.")
    pr.add_argument("--repo", required=True, help="owner/name")
    pr.add_argument("--pr", type=int, required=True)
    pr.add_argument("--tests-file", default=None)
    pr.add_argument("--dry-run", action="store_true")
    pr.set_defaults(func=cmd_review_pr)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:  # noqa: BLE001 - surface a clean CLI error
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
