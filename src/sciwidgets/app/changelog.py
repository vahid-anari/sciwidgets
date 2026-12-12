"""Release notes from an app's CHANGELOG.md, and when to show them as "What's New" (no Qt).

The changelog has one ``##`` section per version, newest first, as the apps' changelogs do::

    ## Unreleased

    - not released yet (never shown)

    ## 10.12.0 — 2026-12-20

    - what changed …

Keep-a-Changelog headings (``## [1.2.0] - 2026-12-20``) and a leading ``v`` work too. Text before
the first ``##`` (the title and intro) is ignored. ``## Unreleased`` is left out, but
``## Unreleased (0.1.0)`` counts as the notes of 0.1.0 (a first version still being written).

The rule (see :mod:`sciwidgets.app.whats_new` for the window): the notice is due when the
running version is in a newer *series* (major.minor) than the version the user last dismissed
with "Don't show again"; a patch release (10.12.0 → 10.12.1) never makes it due. It then shows
every version after the dismissed one up to the running one, newest first.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Union

from .update import parse_version, version_known

__all__ = ["Release", "parse_changelog", "read_changelog", "series", "is_due", "notes_since",
           "notes_of_series", "notes_markdown"]

_HEADING = re.compile(r"^##(?!#)\s*(.*?)\s*$")
_VERSION = re.compile(r"^\[?[vV]?(\d+(?:\.\d+)*)\]?")
_UNRELEASED = re.compile(r"^\[?unreleased\]?\s*(?:\(\s*[vV]?(\d+(?:\.\d+)*)\s*\))?", re.IGNORECASE)


@dataclass(frozen=True)
class Release:
    """One version's section of the changelog.

    Attributes:
        version: e.g. ``"10.12.0"``.
        title: The heading without ``##``, e.g. ``"10.12.0 — 2026-12-20"``.
        body: The Markdown under the heading (stripped).
    """

    version: str
    title: str
    body: str

    @property
    def key(self) -> tuple[int, ...]:
        """The version as a tuple of three or more numbers, for comparing."""
        return _key(self.version)


def _key(version: str) -> tuple[int, ...]:
    parts = parse_version(version)
    return parts + (0,) * (3 - len(parts))


def series(version: str) -> tuple[int, int]:
    """``"10.12.3"`` → ``(10, 12)``: the major and minor numbers."""
    return _key(version)[:2]  # type: ignore[return-value]


def parse_changelog(text: str) -> list[Release]:
    """The versions of a changelog, in the file's order; ``## Unreleased`` is left out."""
    releases: list[Release] = []
    current: tuple[str, str] | None = None
    lines: list[str] = []
    in_fence = False

    def close() -> None:
        if current is not None:
            releases.append(Release(current[0], current[1], "\n".join(lines).strip()))

    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        heading = None if in_fence else _HEADING.match(line)
        if heading is None:
            lines.append(line)
            continue
        close()
        lines = []
        title = heading.group(1)
        unreleased = _UNRELEASED.match(title)
        found = _VERSION.match(title)
        if unreleased:
            current = (unreleased.group(1), title) if unreleased.group(1) else None
        elif found:
            current = (found.group(1), title.replace("[", "").replace("]", ""))
        else:
            current = None
    close()
    return releases


def read_changelog(source: Union[str, Path, object, None]) -> str:
    """The changelog's text: ``source`` is the text itself (a ``str``), a ``Path``, or a resource.

    A resource is anything with ``read_text`` (``importlib.resources.files(pkg) / "CHANGELOG.md"``).
    A file that is missing or unreadable gives ``""``.
    """
    if source is None:
        return ""
    if isinstance(source, str):
        return source
    try:
        return source.read_text(encoding="utf-8")  # type: ignore[union-attr]
    except (OSError, AttributeError, UnicodeDecodeError):
        return ""


def is_due(current: str, dismissed: str | None) -> bool:
    """Whether "What's New" should open at start-up.

    ``True`` when nothing was dismissed yet, or ``current`` is in a newer major.minor series than
    ``dismissed``. ``False`` for an unknown running version (not installed as a package) and for
    an older one (a downgrade).
    """
    if not version_known(current):
        return False
    if not dismissed or not version_known(dismissed):
        return True
    return series(current) > series(dismissed)


def notes_since(releases: list[Release], dismissed: str | None, current: str) -> list[Release]:
    """The versions after ``dismissed`` up to ``current``, newest first.

    With nothing dismissed (first start) only the running series: x.y.0 … ``current``.
    """
    top = _key(current)
    if dismissed and version_known(dismissed):
        low = _key(dismissed)
        picked = [r for r in releases if low < r.key <= top]
    else:
        picked = [r for r in releases if series(r.version) == series(current) and r.key <= top]
    return sorted(picked, key=lambda r: r.key, reverse=True)


def notes_of_series(releases: list[Release], current: str, *, all_versions: bool = False) -> list[Release]:
    """The running series' versions up to ``current`` (x.y.0 … x.y.z), or every version up to it,
    newest first (Help ▸ What's New)."""
    top = _key(current)
    picked = [r for r in releases if r.key <= top and (all_versions or series(r.version) == series(current))]
    return sorted(picked, key=lambda r: r.key, reverse=True)


def _demote(body: str) -> str:
    """Headings inside a version's notes (``### Added``) one level below the version's ``###``."""
    out, in_fence = [], False
    for line in body.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        if not in_fence and re.match(r"#{1,5}\s", line):
            line = "#" * max(4 - line.index(" "), 1) + line  # at least ####
        out.append(line)
    return "\n".join(out)


def notes_markdown(releases: list[Release]) -> str:
    """One Markdown text, a ``###`` heading per version (its changelog heading); headings in the
    notes become ``####`` or smaller."""
    return "\n\n".join(f"### {r.title}\n\n{_demote(r.body)}".rstrip() for r in releases)
