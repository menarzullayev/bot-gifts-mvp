"""Smoke tests: every root script parses without being executed."""

import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_all_scripts_parse() -> None:
    for path in sorted(ROOT.glob("*.py")):
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
