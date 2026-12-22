"""Command line.

    proposal-checker proposal.txt --job job.txt
    cat proposal.txt | proposal-checker - --json
    proposal-checker draft-a.txt draft-b.txt --job job.txt
"""
from __future__ import annotations

import argparse
import json
import sys

from .checker import Report, check_proposal


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _print_report(report: Report, name: str = "") -> None:
    print(f"\n{report.total}/100  [{report.grade}]  {report.words} words{'  ' + name if name else ''}\n")
    for c in report.checks:
        filled = int(round(16 * c.points / c.max_points))
        print(f"  {c.name:<10} {'#' * filled}{'.' * (16 - filled)} {c.points:>4.0f}/{c.max_points:<3.0f} {'; '.join(c.notes)}")
    if report.fixes:
        print("\n  Fix first:")
        for i, fix in enumerate(report.fixes, 1):
            print(f"  {i}. {fix}")
    print()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="proposal-checker", description="Grade an Upwork proposal 0 to 100.")
    ap.add_argument("proposal", nargs="+", help="text file with the proposal ('-' for stdin); give several to compare drafts")
    ap.add_argument("--job", help="text file with the job post, for hook and relevance checks")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--min", type=int, default=0, help="exit 1 if the (best) score is below this, for scripts")
    args = ap.parse_args(argv)

    try:
        drafts = [(path, _read(path)) for path in args.proposal]
        job = _read(args.job) if args.job else ""
    except OSError as e:
        ap.error(f"can't read {e.filename}: {e.strerror}")
    except UnicodeDecodeError:
        ap.error("the file is not plain text; save it as .txt (UTF-8) first")
    for path, text in drafts:
        if not text.strip():
            ap.error("the proposal is empty" if len(drafts) == 1 else f"{path} is empty")

    reports = [(path, check_proposal(text, job)) for path, text in drafts]
    reports.sort(key=lambda pair: pair[1].total, reverse=True)
    best = reports[0][1]

    if args.json:
        many = [{"file": path, **r.as_dict()} for path, r in reports]
        print(json.dumps(many if len(reports) > 1 else best.as_dict(), indent=2))
    else:
        if len(reports) > 1:
            print("\nBest first:")
            for path, r in reports:
                print(f"  {r.total:>3}/100  [{r.grade}]  {path}")
        for path, r in reports:
            _print_report(r, path if len(reports) > 1 else "")
    return 1 if best.total < args.min else 0


if __name__ == "__main__":
    raise SystemExit(main())
