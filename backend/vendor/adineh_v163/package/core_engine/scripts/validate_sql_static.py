"""Lightweight lexical sanity checks for migration files; does not parse PostgreSQL grammar."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = ROOT / "supabase" / "migrations"


def strip_sql_literals_comments(source: str) -> tuple[str, str]:
    out = []
    i = 0
    state = "normal"
    while i < len(source):
        if state == "normal":
            if source.startswith("--", i):
                state = "line"; i += 2; continue
            if source.startswith("/*", i):
                state = "block"; i += 2; continue
            if source.startswith("$$", i):
                state = "dollar"; i += 2; continue
            if source[i] == "'":
                state = "single"; i += 1; continue
            if source[i] == '"':
                state = "double"; i += 1; continue
            out.append(source[i]); i += 1
        elif state == "line":
            if source[i] == "\n":
                state = "normal"; out.append("\n")
            i += 1
        elif state == "block":
            if source.startswith("*/", i):
                state = "normal"; i += 2
            else:
                i += 1
        elif state == "dollar":
            if source.startswith("$$", i):
                state = "normal"; i += 2
            else:
                i += 1
        elif state == "single":
            if source.startswith("''", i):
                i += 2
            elif source[i] == "'":
                state = "normal"; i += 1
            else:
                i += 1
        elif state == "double":
            if source.startswith('""', i):
                i += 2
            elif source[i] == '"':
                state = "normal"; i += 1
            else:
                i += 1
    return "".join(out), state


def validate(path: Path) -> list[str]:
    source = path.read_text(encoding="utf-8")
    text, state = strip_sql_literals_comments(source)
    errors = []
    if state != "normal":
        errors.append(f"unterminated lexical state: {state}")
    balance = 0
    minimum = 0
    for char in text:
        if char == "(": balance += 1
        elif char == ")":
            balance -= 1
            minimum = min(minimum, balance)
    if balance != 0 or minimum < 0:
        errors.append(f"unbalanced parentheses: final={balance}, minimum={minimum}")
    begins = len(re.findall(r"(?im)^\s*begin\s*;", text))
    commits = len(re.findall(r"(?im)^\s*commit\s*;", text))
    if begins != commits:
        errors.append(f"BEGIN/COMMIT count mismatch: {begins}/{commits}")
    if "foreach_policy_placeholder" in source:
        errors.append("unfinished placeholder token found")
    return errors


def main() -> int:
    files = sorted(MIGRATIONS.glob("*.sql"))
    if not files:
        print("FAIL: no SQL migrations found")
        return 1
    failed = False
    for path in files:
        errors = validate(path)
        if errors:
            failed = True
            print(f"FAIL {path.name}: " + "; ".join(errors))
        else:
            print(f"PASS {path.name}")
    print("PASS: SQL lexical sanity only; execute all migrations in Supabase staging before release." if not failed else "FAIL: SQL lexical sanity errors")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
