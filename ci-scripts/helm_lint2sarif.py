import argparse
import json
from pathlib import Path
import re
import sys

# Mapping helm lint level to SARIF allowed values.
level_map = {"error": "error", "warning": "warning", "info": "note"}

sarif = {
    "version": "2.1.0",
    "runs": [
        {
            "tool": {
                "driver": {
                    "name": "helm lint",
                    "informationUri": "https://helm.sh/docs/helm/helm_lint/",
                }
            },
            "results": [],
        }
    ],
}

lint_regex = re.compile(
    r"\[(?P<level>ERROR|WARNING|INFO)\]\s+(?P<file>[^:]+):(?P<message>.*)"
)
line_regex = re.compile(r"yaml: line (\d+):")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-r",
        "--rewrite-root",
        metavar="NEW_ROOT",
        help="Rewrite all file paths to be under NEW_ROOT",
    )
    args = parser.parse_args()

    for line in sys.stdin:
        match = lint_regex.match(line)
        if match:
            level = match.group("level").lower()
            sarif_level = level_map.get(level, "none")
            file = match.group("file").strip()
            if args.rewrite_root:
                file = str(Path(args.rewrite_root, file))
            message = match.group("message").strip()
            line_match = line_regex.search(message)
            location = {"physicalLocation": {"artifactLocation": {"uri": file}}}
            if line_match:
                location["physicalLocation"]["region"] = {
                    "startLine": int(line_match.group(1))
                }
            sarif["runs"][0]["results"].append(
                {
                    "level": sarif_level,
                    "ruleId": "HELM-LINT",
                    "message": {"text": message},
                    "locations": [location],
                }
            )

    json.dump(sarif, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
