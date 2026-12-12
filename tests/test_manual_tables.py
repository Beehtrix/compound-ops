"""A mismatched header and delimiter prevent GitHub from rendering a table."""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "manual-zh.md"


def test_parameter_tables_have_matching_delimiters():
    lines = DOC.read_text(encoding="utf-8").splitlines()
    headers = [i for i, line in enumerate(lines) if re.match(r"^\|\s*参数\s*\|", line)]
    assert headers, "no parameter tables found"
    errors = []
    for i in headers:
        delimiter = lines[i + 1] if i + 1 < len(lines) else ""
        if (delimiter.count("|") != lines[i].count("|")
                or not re.fullmatch(r"\|(?:\s*:?-+:?\s*\|)+", delimiter)):
            errors.append(f"line {i + 2}: {lines[i]} followed by {delimiter!r}")
    assert not errors, "\n".join(errors)
