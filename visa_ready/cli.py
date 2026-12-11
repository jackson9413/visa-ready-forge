"""Command line interface for visa-ready-forge."""

import argparse
import sys

from .engine import PROFILES, analyse
from .exports import to_csv, to_ics, to_json, to_markdown
from .samples import _samples


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="visa-ready-forge",
        description="Check a trip brief for visa, passport and entry "
                    "problems before you book.")
    parser.add_argument("brief", nargs="?", help="path to a brief file")
    parser.add_argument("--format", default="text",
                        choices=["text", "markdown", "json", "csv", "ics"],
                        help="output format")
    parser.add_argument("--profile", default="general",
                        choices=sorted(PROFILES.keys()),
                        help="scoring profile")
    parser.add_argument("--samples", action="store_true",
                        help="list the built-in sample briefs")
    parser.add_argument("--sample", help="print one sample brief by id")
    args = parser.parse_args(argv)

    if args.samples:
        for s in _samples():
            print("%-20s %s" % (s["id"], s["title"]))
        return 0

    if args.sample:
        sample = next((s for s in _samples() if s["id"] == args.sample), None)
        if not sample:
            print("No such sample.", file=sys.stderr)
            return 1
        print(sample["brief"])
        return 0

    if not args.brief:
        parser.print_help()
        return 1

    try:
        with open(args.brief, "r", encoding="utf-8") as handle:
            brief = handle.read()
    except OSError as exc:
        print("Could not read the brief: %s" % exc, file=sys.stderr)
        return 1

    result = analyse(brief, profile=args.profile)

    if args.format == "json":
        print(to_json(result))
    elif args.format == "markdown":
        print(to_markdown(result))
    elif args.format == "csv":
        print(to_csv(result))
    elif args.format == "ics":
        print(to_ics(result))
    else:
        print("Readiness %d/100 - %s" % (result["score"],
                                         result["verdict_label"]))
        print(result["verdict_advice"])
        print("")
        for axis, label in result["axis_labels"].items():
            print("  %-32s %3d" % (label, result["axis_scores"][axis]))
        print("")
        counts = result["counts"]
        print("Findings: %d critical, %d high, %d medium, %d low"
              % (counts.get("critical", 0), counts.get("high", 0),
                 counts.get("medium", 0), counts.get("low", 0)))
        for f in result["findings"]:
            if f["severity"] in ("critical", "high"):
                print("  [%s] %s" % (f["severity"].upper(), f["title"]))
        if result["deadlines"]:
            print("")
            print("Deadlines")
            for d in result["deadlines"]:
                print("  %s  %s" % (d["date"], d["label"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
