"""A release takes the version from pyproject.toml; everything that shows the version has to agree with it."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

import ai_trading_agent

ROOT = Path(__file__).resolve().parent.parent


def _release_notes():
    spec = importlib.util.spec_from_file_location("release_notes", ROOT / "scripts" / "release_notes.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_version_agrees_everywhere():
    rn = _release_notes()
    version = rn.project_version(ROOT)
    assert ai_trading_agent.__version__ == version
    newest = re.search(r"^## (\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert newest and newest.group(1) == version, "CHANGELOG.md: the newest section is not the project version"


def test_the_pypi_readme_has_only_absolute_links():
    """PyPI shows README.md on its own; the build rewrites its relative links and images (pyproject.toml)."""
    tomllib = pytest.importorskip("tomllib")
    hook = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["hatch"]["metadata"]["hooks"][
        "fancy-pypi-readme"]
    text = "".join((ROOT / f["path"]).read_text(encoding="utf-8") for f in hook["fragments"])
    for s in hook["substitutions"]:
        text = re.sub(s["pattern"], s["replacement"], text)
    assert not re.findall(r"\]\((?!https?:|mailto:)[^)\s]+\)", text)
    assert not re.findall(r'(?:src|href)="(?!https?:|mailto:)[^"]*"', text)
    assert "https://raw.githubusercontent.com/zeeekh35k/ai-trading-agent/main/" in text



