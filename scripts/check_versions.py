"""Fail if version numbers drift across packages."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = [
    "pyproject.toml", "src/dokan_toolkit/__init__.py",
    "ports/javascript/package.json", "ports/typescript/package.json",
    "ports/rust/Cargo.toml",
]
versions = {}
for name in FILES:
    text = (ROOT / name).read_text(encoding="utf-8")
    match = re.search(r'(\d+\.\d+\.\d+)', text)
    versions[name] = match.group(1) if match else "missing"
print(versions)
sys.exit(0 if len(set(versions.values())) == 1 else 1)
