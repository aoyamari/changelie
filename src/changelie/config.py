"""Static configuration: supported package layouts, eval ground-truth wiring, leak patterns.

Ground truth here is only ever used AFTER verification (attribution / recall). It is never sent
to the model; `leak_patterns()` is what `leak_guard` enforces on every outgoing request.
"""

from __future__ import annotations

import functools
import re
from typing import TypedDict

import requests

class PackageSpec(TypedDict):
    """Where things live inside a package's official sdist (pure-Python packages)."""
    subdirs: tuple[str, ...]      # source + test directories packed into Msg1/Msg2
    skip_parts: set[str]          # path components to drop
    changelog: str                # changelog file, relative to the sdist root
    changelog_head: str           # regex (re.M) matching one release heading; group 1 = version
    deprecations: str | None      # optional deprecations page
    import_name: str              # top-level module probes may import


# Package layouts. Only pytest is wired up and evaluated so far.
PACKAGES: dict[str, PackageSpec] = {
    "pytest": {
        "subdirs": ("src", "testing"),
        "skip_parts": {"__pycache__", "pytest.egg-info"},
        "changelog": "doc/en/changelog.rst",
        "changelog_head": r"^pytest (\S+) \(\d{4}-\d{2}-\d{2}\)\n=+\n",
        "deprecations": "doc/en/deprecations.rst",
        "import_name": "pytest",
    },
}

# Eval-only: upstream regressions of a release, and the (fix commit, parent) venvs used to attribute
# a verified divergence causally (probe passes at the fix commit and fails at its parent).
GROUND_TRUTH = {
    ("pytest", "9.0.3", "9.1.0"): {
        "targets": {
            "#14591": ("c-2952caf8f", "c-2952caf8fp1"),
            "#14608": ("c-f36b07a43", "c-f36b07a43p1"),
            "#14683": ("c-ef052d0bc", "c-ef052d0bcp1"),
        },
        "later_releases": ("9.1.1", "9.2.0"),
        "leak_issues": ("14591", "14608", "14683", "14942"),
    },
}
# Issue numbers that must never reach a prompt for any pair at or before 9.1.0.
EVAL_ISSUES = ("14591", "14608", "14683", "14942")


def vtuple(v: str) -> tuple:
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.]", v))


@functools.lru_cache(None)
def releases(pkg: str) -> tuple[str, ...]:
    d = requests.get(f"https://pypi.org/pypi/{pkg}/json", timeout=30).json()
    return tuple(sorted((v for v in d["releases"] if re.fullmatch(r"\d+(\.\d+)*", v)), key=vtuple))


def leak_patterns(pkg: str, va: str, vb: str) -> list[str]:
    """Every release newer than vB is future knowledge; so are the eval issue numbers when vB <= 9.1.0."""
    pats = [r"\b" + re.escape(v) + r"\b" for v in releases(pkg) if vtuple(v) > vtuple(vb)]
    if pkg == "pytest" and vtuple(vb) <= vtuple("9.1.0"):
        pats += [r"\b" + i + r"\b" for i in EVAL_ISSUES]
    return pats


def find_leaks(text: str, pats: list[str]) -> list[str]:
    return [p for p in pats if re.search(p, text)]
