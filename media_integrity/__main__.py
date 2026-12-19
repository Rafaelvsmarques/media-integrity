import argparse
import sys
from .core import (MediaError, compare_files, generate_demo, inspect_file, report, write_report)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local media integrity comparison, not authenticity verification.")
    sub = parser.add_subparsers(dest="action", required=True)
    inspect = sub.add_parser("inspect", help="Hash media and optionally extract metadata.")
    inspect.add_argument("file")
    compare = sub.add_parser("compare", help="Compare hashes and selected metadata.")
    compare.add_argument("first")
    compare.add_argument("second")
    for command in (inspect, compare):
        command.add_argument("--probe", action="store_true", help="Use local ffprobe when available.")
        command.add_argument("--output", help="Write a new JSON report; refuses overwrites.")
    demo = sub.add_parser("demo", help="Generate fictional WAV files to demonstrate comparison.")
    demo.add_argument("directory")
    args = parser.parse_args(argv)
    try:
        if args.action == "demo":
            paths = generate_demo(args.directory)
            print("\n".join(str(path) for path in paths))
            return 0
        if args.action == "inspect":
            payload = inspect_file(args.file, probe=args.probe)
        else:
            payload = compare_files(args.first, args.second, probe=args.probe)
        print(write_report(report(payload, args.action), args.output), end="")
    except (MediaError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
