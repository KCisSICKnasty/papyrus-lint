from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def scan_psc_text(text: str, path_label: str) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    i = 0
    n = len(text)
    line = 1
    col = 1
    in_string = False
    in_block = False
    in_doc = False

    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""

        if in_block:
            if ch == "/" and nxt == ";":
                in_block = False
                i += 2
                col += 2
                continue
        elif in_doc:
            if ch == "}":
                in_doc = False
                i += 1
                col += 1
                continue
        elif in_string:
            if ch == "\\" and i + 1 < n:
                if nxt == "\n":
                    line += 1
                    col = 1
                else:
                    col += 2
                i += 2
                continue
            if ch == '"':
                in_string = False
        else:
            if ch == '"':
                in_string = True
            elif ch == ";" and nxt == "/":
                findings.append({"path": path_label, "line": line, "column": col, "rule": "no-block-comment"})
                in_block = True
                i += 2
                col += 2
                continue
            elif ch == ";":
                findings.append({"path": path_label, "line": line, "column": col, "rule": "no-line-comment"})
                while i < n and text[i] != "\n":
                    i += 1
                    col += 1
                continue
            elif ch == "{":
                findings.append({"path": path_label, "line": line, "column": col, "rule": "no-doc-comment"})
                in_doc = True

        if ch == "\n":
            line += 1
            col = 1
        else:
            col += 1
        i += 1

    return findings


def collect_psc_files(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in targets:
        p = Path(raw)
        if p.is_file() and p.suffix.lower() == ".psc":
            files.append(p)
        elif p.is_dir():
            files.extend(sorted(x for x in p.rglob("*.psc") if x.is_file()))
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description="SICKnasty Suite zero-comment Papyrus checker")
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()

    files = collect_psc_files(args.paths)
    findings: list[dict[str, object]] = []
    for fp in files:
        text = fp.read_text(encoding="utf-8", errors="replace")
        findings.extend(scan_psc_text(text, str(fp)))

    if args.format == "json":
        payload = {
            "success": len(findings) == 0,
            "files_scanned": len(files),
            "total_diagnostics": len(findings),
            "diagnostics": findings,
        }
        print(json.dumps(payload, indent=2))
    else:
        for f in findings:
            print(f"{f['path']}:{f['line']}:{f['column']}: {f['rule']}")
        print(f"Checked {len(files)} file(s), {len(findings)} diagnostic(s).")

    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
