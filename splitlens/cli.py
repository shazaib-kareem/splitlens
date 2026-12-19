"""Command line interface, also used by the optional desktop picker."""
import argparse
import sys
from pathlib import Path

from . import __version__
from .audit import scan
from .report import write_reports

BLOCKERS = {"leak", "conflict", "unreadable", "empty"}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Audit image classification folders without changing them.")
    parser.add_argument("folder", type=Path, help="Parent of train, val and/or test")
    parser.add_argument("-o", "--out", type=Path, default=Path("splitlens-report"),
                        help="Destination outside the dataset. Existing report files are replaced.")
    parser.add_argument("--previews", action="store_true", help="Embed small copies of images in HTML")
    parser.add_argument("--exact-only", action="store_true", help="Skip perceptual matches")
    parser.add_argument("--distance", type=int, default=5, metavar="0..8", help="Maximum dHash distance")
    parser.add_argument("--fail-on", choices=("never", "critical", "any"), default="never")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        report = scan(args.folder, args.distance, not args.exact_only)
        write_reports(args.folder, args.out, report, args.previews)
    except (ValueError, OSError) as exc:
        print(f"SplitLens: {exc}", file=sys.stderr)
        return 2
    print(f"{len(report['items'])} files | {len(report['findings'])} findings | {args.out / 'index.html'}")
    for key, count in report["summary"].items():
        print(f"  {key}: {count}")
    for note in report["notes"]:
        print(note, file=sys.stderr)
    if report["similarity"] == "partial":
        return 3
    if args.fail_on == "any" and report["findings"]:
        return 1
    if args.fail_on == "critical" and BLOCKERS.intersection(report["summary"]):
        return 1
    return 0
