"""The "What's New" notice every sciwidgets app shares: release notes from its CHANGELOG.md.

At start-up the notice opens when the running version is in a newer major.minor series than the
one the user last dismissed with "Don't show again" (a patch release never opens it), and shows
the notes of every version since, newest first. Closing it without the box ticked shows it
again at the next start; with the box ticked the running version is stored in ``QSettings``
and the notice stays quiet until the next minor or major version. Help ▸ What's New opens the
same window on demand::

    whats_new = WhatsNew(window, APP, importlib.resources.files("myapp") / "CHANGELOG.md")
    QTimer.singleShot(0, whats_new.show_if_new)      # at start-up, once the window is shown
    whats_new_action.triggered.connect(whats_new.show)

:class:`~sciwidgets.app.help.AppHelp` builds one when given ``changelog=`` and adds the menu item.
The rules and the changelog format are in :mod:`sciwidgets.app.changelog`. The start-up notice
never opens when the environment variable ``SCIWIDGETS_NO_WHATS_NEW`` is set (the documentation
pictures of :mod:`sciwidgets.devtools` set it).
"""

from __future__ import annotations

import os
from html import escape
from pathlib import Path
from typing import Sequence, Union

from PySide6.QtCore import QCoreApplication, QObject, QSettings, Qt
from PySide6.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton, QTextBrowser, QVBoxLayout, QWidget

from ..dialogs import show_information
from . import AppInfo
from .changelog import (
    Release,
    is_due,
    notes_markdown,
    notes_of_series,
    notes_since,
    parse_changelog,
    read_changelog,
)
from .update import version_known

__all__ = ["WhatsNew", "WhatsNewDialog", "SETTINGS_KEY", "DISABLE_ENV"]

SETTINGS_KEY = "whats_new/dismissed_version"
"""Where the version last dismissed with "Don't show again" is kept."""

DISABLE_ENV = "SCIWIDGETS_NO_WHATS_NEW"
"""Set (to anything but ``""``/``"0"``) to keep the start-up notice closed."""


class WhatsNewDialog(QDialog):
    """The release notes of one or more versions, newest first.

    Args:
        info: The app.
        releases: The versions to show, newest first.
        parent: Optional parent widget.
        heading: Text above the notes (HTML); a default names the app and version.
        offer_dismiss: Show the "Don't show again" box (the start-up notice).
        all_releases: When given, a "Show all versions" box switches between ``releases`` and
            these (Help ▸ What's New).

    Attributes:
        dont_show: The "Don't show again" box (hidden unless ``offer_dismiss``).
        show_all: The "Show all versions" box (hidden without ``all_releases``).
        browser: The ``QTextBrowser`` with the notes (Markdown; links open in the browser).
    """

    def __init__(self, info: AppInfo, releases: Sequence[Release], parent: QWidget | None = None, *,
                 heading: str = "", offer_dismiss: bool = False,
                 all_releases: Sequence[Release] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"What's New in {info.name}")
        self.resize(640, 540)
        self._releases = list(releases)
        self._all = list(all_releases) if all_releases is not None else None

        label = QLabel(heading or f"<b>{escape(info.name)} {escape(info.version)}</b>")
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.browser = QTextBrowser(self)  # Qt's palette: follows the light or dark scheme
        self.browser.setOpenExternalLinks(True)

        self.dont_show = QCheckBox("Don't show again")
        self.dont_show.setToolTip("Stay quiet until the next minor or major version.")
        self.dont_show.setVisible(offer_dismiss)
        self.show_all = QCheckBox("Show all versions")
        self.show_all.setVisible(self._all is not None and len(self._all) > len(self._releases))
        self.show_all.toggled.connect(self._fill)
        close = QPushButton("Close")
        close.setDefault(True)
        close.clicked.connect(self.accept)

        buttons = QHBoxLayout()
        buttons.addWidget(self.dont_show)
        buttons.addWidget(self.show_all)
        buttons.addStretch(1)
        buttons.addWidget(close)

        layout = QVBoxLayout(self)
        layout.addWidget(label)
        layout.addWidget(self.browser, 1)
        layout.addLayout(buttons)
        self._fill()

    def shown_releases(self) -> list[Release]:
        """The versions shown now."""
        return list(self._all) if self.show_all.isChecked() and self._all is not None else list(self._releases)

    def _fill(self) -> None:
        self.browser.setMarkdown(notes_markdown(self.shown_releases()))
        self.browser.verticalScrollBar().setValue(0)


class WhatsNew(QObject):
    """The start-up notice and Help ▸ What's New for one main window.

    Args:
        window: The main window (parent of the dialog).
        info: The app; ``info.version`` is the running version.
        changelog: The changelog's text (a ``str``), its ``Path``, or a package resource
            (``importlib.resources.files("myapp") / "CHANGELOG.md"``). Package it with the app.
        settings: Where the dismissed version is kept; by default ``QSettings()`` of the
            application's organization and name (the app's name when they are not set).
        key: The settings key.
    """

    def __init__(self, window: QWidget | None, info: AppInfo, changelog: Union[str, Path, object], *,
                 settings: QSettings | None = None, key: str = SETTINGS_KEY) -> None:
        super().__init__(window)
        self._window = window
        self.info = info
        self._source = changelog
        self._releases: list[Release] | None = None
        if settings is None:
            settings = QSettings(QCoreApplication.organizationName() or info.name,
                                 QCoreApplication.applicationName() or info.name)
        self.settings = settings
        self.key = key
        self._open = False

    # ----- notes and settings -----
    def releases(self) -> list[Release]:
        """Every version in the changelog (read once)."""
        if self._releases is None:
            self._releases = parse_changelog(read_changelog(self._source))
        return self._releases

    def dismissed_version(self) -> str:
        """The version last dismissed with "Don't show again", or ``""``."""
        value = self.settings.value(self.key, "")
        return str(value) if value else ""

    def dismiss(self) -> None:
        """Stay quiet until the next minor or major version (what "Don't show again" does)."""
        self.settings.setValue(self.key, self.info.version)
        self.settings.sync()

    def reset(self) -> None:
        """Forget the dismissed version: the notice opens again at the next start."""
        self.settings.remove(self.key)
        self.settings.sync()

    def startup_notes(self) -> list[Release]:
        """What the start-up notice would show now (empty when it is not due)."""
        dismissed = self.dismissed_version()
        if not is_due(self.info.version, dismissed):
            return []
        return notes_since(self.releases(), dismissed, self.info.version)

    def is_due(self) -> bool:
        """Whether :meth:`show_if_new` would open the notice."""
        if os.environ.get(DISABLE_ENV, "") not in ("", "0"):
            return False
        return bool(self.startup_notes())

    @property
    def is_open(self) -> bool:
        """Whether the notice (or Help ▸ What's New) is open."""
        return self._open

    # ----- the windows -----
    def show_if_new(self) -> bool:
        """At start-up: open the notice if it is due; returns whether it opened."""
        if self._open or not self.is_due():
            return False
        notes = self.startup_notes()
        dismissed = self.dismissed_version()
        if dismissed and len(notes) > 1:
            since = f"<br>Changes since version {escape(dismissed)}:"
        else:
            since = ""
        heading = f"<b>{escape(self.info.name)} {escape(self.info.version)}</b>{since}"
        dialog = WhatsNewDialog(self.info, notes, self._window, heading=heading, offer_dismiss=True)
        self._run(dialog)
        if dialog.dont_show.isChecked():
            self.dismiss()
        return True

    def show(self, all_versions: bool = False) -> None:
        """Help ▸ What's New: the running series' notes (x.y.0 … x.y.z), with a box to show every version.

        ``all_versions=True`` starts with every version shown. A version that is unknown (an
        app not installed as a package) shows every version. Settings are not touched.
        """
        if self._open:
            return
        releases = self.releases()
        if not releases:
            show_information(f"What's New in {self.info.name}",
                             f"The release notes are not included in this installation of {escape(self.info.name)}.",
                             parent=self._window)
            return
        if version_known(self.info.version):
            current = notes_of_series(releases, self.info.version)
            everything = notes_of_series(releases, self.info.version, all_versions=True)
        else:
            current = everything = sorted(releases, key=lambda r: r.key, reverse=True)
        if not current:  # the running version has no notes yet: show what there is
            current, all_versions = everything, True
        dialog = WhatsNewDialog(self.info, current, self._window, all_releases=everything)
        if all_versions:
            dialog.show_all.setChecked(True)
        self._run(dialog)

    def _run(self, dialog: WhatsNewDialog) -> None:
        self._open = True
        try:
            dialog.exec()
        finally:
            self._open = False
            dialog.deleteLater()
