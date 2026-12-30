"""Read-only preflight for whole-document replacement plans."""
import argparse
import json
import re
import sys
from pathlib import Path

COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def has_content(text):
    """A plan that consists only of complete HTML comments or whitespace is empty."""
    return bool(COMMENT.sub("", text).strip())


def check_plan(plan):
    if not isinstance(plan, list):
        raise ValueError("plan must be a JSON array")
    blocked = []
    for index, item in enumerate(plan):
        if not isinstance(item, dict) or type(item.get("auto_fixable")) is not bool:
            raise ValueError(f"entry {index}: auto_fixable must be boolean")
        if not item["auto_fixable"]:
            continue
        old, new = item.get("current_content"), item.get("proposed_content")
        if not isinstance(old, str) or not isinstance(new, str):
            raise ValueError(f"entry {index}: current_content and proposed_content must be strings")
        if not has_content(new):
            reason = "replacement discards visible document content" if has_content(old) else "replacement supplies no visible document content"
            blocked.append({"index": index, "reason": reason})
    return blocked


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args(argv)
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        blocked = check_plan(plan)
    except (ValueError, OSError):
        # No raw proposed text or absolute path is emitted.
        print("Unable to validate plan: invalid fields, JSON or unreadable file.", file=sys.stderr)
        return 2
    print(json.dumps({"blocked": blocked}, indent=2))
    return 1 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
