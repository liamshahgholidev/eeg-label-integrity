"""Command-line entry point."""
import argparse
import json
from pathlib import Path
import sys

from .audit import audit_file


def main(argv=None):
    parser = argparse.ArgumentParser(description="Inspect an EDF and optional BIDS sidecars without modifying inputs.")
    parser.add_argument("edf", help="EDF recording")
    parser.add_argument("--sidecar", help="Declared EEG metadata JSON")
    parser.add_argument("--reference", help="Independent EEG metadata JSON for comparison")
    parser.add_argument("--events", help="BIDS events TSV to check")
    parser.add_argument("--manifest", help="Trusted recording-pairing manifest JSON")
    parser.add_argument("--record-id", help="Expected recording ID in manifest")
    parser.add_argument("--json-out", help="Write audit report JSON to this path")
    args = parser.parse_args(argv)
    try:
        if (args.manifest is None) != (args.record_id is None):
            raise ValueError("--manifest and --record-id must be provided together")
        # Never allow the report to overwrite any input, including symlink aliases.
        if args.json_out:
            dest = Path(args.json_out).resolve()
            if any(dest == Path(p).resolve() for p in (args.edf, args.sidecar, args.reference, args.events, args.manifest) if p):
                raise ValueError("Output path must not overwrite input files")
        report = audit_file(args.edf, args.sidecar, args.reference, args.events, args.manifest, args.record_id)
        print("EEG Integrity Checker | read-only audit")
        for row in report["checks"]:
            print(f'{row["status"].upper():13} {row["check"]}: declared={row["declared"]!s} observed={row["observed"]!s}')
        print("Spectral evidence:", json.dumps(report["line_evidence"]["candidates"]))
        if args.json_out:
            Path(args.json_out).write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
            print("Report written:", args.json_out)
        return 0  # Findings are evidence; nonzero is reserved for execution errors.
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Audit failed: {exc}", file=sys.stderr)
        return 2
