"""Fail closed on unreadable files. Never echo matching content."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# BEGIN RULES
NAMES = ("W-" "1212", "person_" "map", "sovereign_" "gate", "core_" "bus",
         "ai-" "infra", "ding" "talk", "we" "chat", "la" "rk")
RULES = {
    "private_path": re.compile(r"/Users/|/home/ter" r"ry\b|[a-z]:[\\/]+Users[\\/]+", re.I),
    "credential": re.compile(r"(?<![a-zA-Z])sk-|AIza|ghp_|xoxb-|-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY"),
    "internal_name": re.compile("|".join(map(re.escape, NAMES)), re.I),
    "email": re.compile(r"[\w.+%-]{1,64}@([\w-]+(?:\.[\w-]+)*\.[a-z]{2,})", re.I),
    "phone": re.compile(r"(?<![\w.])(?:\+?\d{10,15}|\+?\d{1,3}[- ]\d{9,11}|(?:\+?\d{1,3}[ .-]?)?\(?\d{2,4}\)?[ .-]?\d{3,4}[ .-]\d{4}|\+\d[ ()-]*(?:\d[ ()-]*){7,13}\d)(?!\w)"),
}
ALLOWED = {"example.com", "example.org", "example.net", "apache.org"}
# END RULES


def findings(line):
    for kind, pattern in RULES.items():
        for hit in pattern.finditer(line):
            if kind == "email" and hit[1].lower() in ALLOWED:
                continue
            yield kind


def media(data):
    return (data.startswith((b'\x89PNG\r\n\x1a\n', b'GIF89a', b'GIF87a', b'\xff\xd8\xff'))
            or data[:1] == b'\0' and data[4:8] == b'ftyp')


def audit(root):
    errors = []
    count = skipped = 0

    def failed(exc):
        errors.append(dict(kind="unreadable", file="redacted"))

    for directory, dirs, files in os.walk(root, onerror=failed):
        dirs[:] = sorted(d for d in dirs if d not in {".git", "__pycache__"})
        for name in sorted(dirs + files):
            path = Path(directory) / name
            rel = path.relative_to(root).as_posix()
            sensitive = any(findings(rel))
            if sensitive:
                errors.append(dict(kind="sensitive_filename", file="redacted"))
            if path.is_symlink():
                errors.append(dict(kind="symlink", file="redacted"))
                continue
            if name in dirs:
                continue
            try:
                data = path.read_bytes()
                if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".mov"} and media(data):
                    skipped += 1
                    continue
                content = data.decode("utf-8")
            except (OSError, UnicodeError) as exc:
                failed(exc)
                continue
            count += 1
            definitions = False
            for number, line in enumerate(content.splitlines(), 1):
                if path == Path(__file__) and line in {"# BEGIN RULES", "# END RULES"}:
                    definitions = line == "# BEGIN RULES"
                    continue
                if not definitions:
                    for kind in findings(line):
                        errors.append(dict(file="redacted" if sensitive else rel,
                                           line=number, kind=kind))
    return dict(scanned=count, binary_media=skipped, violations=len(errors), findings=errors)


if __name__ == "__main__":
    report = audit(ROOT)
    print(json.dumps(report, indent=2))
    raise SystemExit(int(bool(report["violations"])))
