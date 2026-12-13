"""Build a single archive with the original and filtered graph inputs."""

import argparse
import json
from zipfile import ZIP_DEFLATED, ZipFile

from compare_port_thresholds import add_arguments, compare, comparison_csv


def encode(value):
    return json.dumps(value, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    args = parser.parse_args()
    cutoffs = json.loads(args.cutoffs.read_text(encoding="utf-8"))
    with ZipFile(args.handoff) as source:
        root, manifest, rows, exports = compare(source, cutoffs)
        if any(name.startswith(root + "predictions_filtered/") for name in source.namelist()):
            raise ValueError("Use the original unfiltered handoff ZIP.")
        summaries = {
            row["method"]: {
                "cutoff": row["cutoff"],
                "boxes": row["boxes"],
                "ports": row["tp"] + row["fp"],
            }
            for row in rows
            if row["variant"] == "filtered"
        }
        additions = {
            **{name: encode(entry) for name, entry in exports.items()},
            "protocol/test_port_confidence_comparison.csv": comparison_csv(rows),
            "filtered_manifest.json": encode(
                {
                    "split": "test",
                    "images": manifest["images"],
                    "cutoff_selected_on": "validation",
                    "filter": "Retain a block and its original ports if detector_score >= cutoff",
                    "models": summaries,
                    "predictions_directory": "predictions_filtered/",
                    "metrics": "protocol/test_port_confidence_comparison.csv",
                }
            ),
        }
        notes = (
            "\n## Confidence-filtered predictions\n\n"
            "Use the same images and tracer for predictions/ and predictions_filtered/. "
            "Both variants use the original block and port IDs. "
            "See filtered_manifest.json for cutoffs and the protocol CSV for scores.\n"
        )
        with ZipFile(args.output, "x", ZIP_DEFLATED) as target:
            for member in source.infolist():
                payload = source.read(member)
                if member.filename == root + "README.md":
                    payload += notes.encode("utf-8")
                target.writestr(member, payload)
            for path, payload in additions.items():
                target.writestr(root + path, payload)

    with ZipFile(args.output) as target:
        if target.testzip() is not None:
            raise ValueError("Handoff ZIP failed its integrity check.")
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
