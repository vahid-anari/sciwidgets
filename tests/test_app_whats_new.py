"""Tests for sciwidgets.app.changelog and sciwidgets.app.whats_new (the What's New notice)."""

import importlib.resources

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QMainWindow, QMenu

from sciwidgets.app import AppInfo
from sciwidgets.app.changelog import (
    is_due,
    notes_markdown,
    notes_of_series,
    notes_since,
    parse_changelog,
    read_changelog,
    series,
)
from sciwidgets.app.help import AppHelp
from sciwidgets.app.whats_new import DISABLE_ENV, SETTINGS_KEY, WhatsNew, WhatsNewDialog

CHANGELOG = """# Changelog

Intro text with a [link](https://example.org).

## Unreleased

- not released yet

## 10.14.1 — 2026-12-20

- fix in 10.14.1

## 10.14.0 — 2026-12-18

### Added

- feature of 10.14.0, see <https://example.org/docs>

## 10.13.0 — 2026-12-10

- feature of 10.13.0

```
## 9.9.9 inside a code block is not a heading
```

## 10.12.0 — 2026-12-01

- feature of 10.12.0

## 10.11.2 — 2026-11-20

- fix in 10.11.2

## 10.11.0 — 2026-11-03

- feature of 10.11.0
"""


def versions(releases):
    return [r.version for r in releases]


# ----- the changelog -----
def test_parse_changelog_skips_intro_and_unreleased():
    releases = parse_changelog(CHANGELOG)
    assert versions(releases) == ["10.14.1", "10.14.0", "10.13.0", "10.12.0", "10.11.2", "10.11.0"]
    assert releases[0].title == "10.14.1 — 2026-12-20"
    assert releases[0].body == "- fix in 10.14.1"
    assert "## 9.9.9 inside a code block" in releases[2].body


def test_parse_keep_a_changelog_headings_and_unreleased_with_version():
    text = "## [Unreleased]\n\n- x\n\n## Unreleased (0.2.0)\n\n- first\n\n## [v0.1.0] - 2026-01-01\n\n- y\n"
    releases = parse_changelog(text)
    assert versions(releases) == ["0.2.0", "0.1.0"]
    assert releases[1].title == "v0.1.0 - 2026-01-01"


def test_notes_markdown_demotes_headings_in_the_notes():
    md = notes_markdown(parse_changelog(CHANGELOG)[:2])
    assert md.startswith("### 10.14.1 — 2026-12-20\n\n- fix in 10.14.1")
    assert "\n#### Added\n" in md


def test_read_changelog_text_path_resource_and_missing(tmp_path):
    path = tmp_path / "CHANGELOG.md"
    path.write_text(CHANGELOG, encoding="utf-8")
    assert read_changelog(CHANGELOG) == CHANGELOG
    assert read_changelog(path) == CHANGELOG
    assert read_changelog(importlib.resources.files("sciwidgets") / "no-such-file.md") == ""
    assert read_changelog(tmp_path / "missing.md") == ""
    assert read_changelog(None) == ""


# ----- the rules -----
def test_series():
    assert series("10.12.3") == (10, 12)
    assert series("v2") == (2, 0)


@pytest.mark.parametrize("current, dismissed, due", [
    ("10.11.0", None, True),          # first start
    ("10.11.0", "", True),
    ("10.11.1", "10.11.0", False),    # patch release: quiet
    ("10.11.9", "10.11.0", False),
    ("10.12.0", "10.11.2", True),     # minor
    ("10.14.1", "10.11.2", True),     # several skipped
    ("11.0.0", "10.14.1", True),      # major
    ("10.11.0", "10.12.0", False),    # downgrade
    ("0+unknown", None, False),       # not installed as a package
    ("0.0.0", "10.0.0", False),
])
def test_is_due(current, dismissed, due):
    assert is_due(current, dismissed) is due


def test_notes_since_collects_every_skipped_version_newest_first():
    releases = parse_changelog(CHANGELOG)
    assert versions(notes_since(releases, "10.11.2", "10.14.1")) == ["10.14.1", "10.14.0", "10.13.0", "10.12.0"]
    assert versions(notes_since(releases, "10.11.0", "10.12.0")) == ["10.12.0", "10.11.2"]
    # first start: only the running series, never newer than the running version
    assert versions(notes_since(releases, None, "10.14.0")) == ["10.14.0"]
    assert versions(notes_since(releases, None, "10.11.2")) == ["10.11.2", "10.11.0"]


def test_notes_of_series():
    releases = parse_changelog(CHANGELOG)
    assert versions(notes_of_series(releases, "10.14.1")) == ["10.14.1", "10.14.0"]
    assert versions(notes_of_series(releases, "10.13.0", all_versions=True)) == [
        "10.13.0", "10.12.0", "10.11.2", "10.11.0"]


# ----- the window -----
def make_info(tmp_path, version):
    return AppInfo(name="Demo App", version=version, dist_name="demo-app", module="demoapp", command="demoapp",
                   github_repo="someone/demo-app", icon=tmp_path / "icon.png", bundle_id="io.github.someone.demoapp",
                   linux_id="demo-app", marker="DemoApp")


@pytest.fixture
def settings(tmp_path):
    return QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)


@pytest.fixture
def window(qapp):
    w = QMainWindow()
    yield w
    w.close()
    w.deleteLater()


class Calls(list):
    """The dialogs shown; ``answer`` says how the fake user closes them."""


@pytest.fixture
def dialogs(monkeypatch):
    """Replace ``exec`` of the dialog: record what it showed, then tick boxes and close as asked."""
    calls = Calls()
    answer = {"dont_show": False}

    def fake_exec(self):
        calls.append(self)
        self.recorded = {"versions": versions(self.shown_releases()), "dont_show": self.dont_show.isVisibleTo(self),
                         "show_all": self.show_all.isVisibleTo(self), "text": self.browser.toPlainText(),
                         "title": self.windowTitle()}
        if answer["dont_show"]:
            self.dont_show.setChecked(True)
        self.reject()
        return 0

    monkeypatch.setattr(WhatsNewDialog, "exec", fake_exec)
    monkeypatch.delenv(DISABLE_ENV, raising=False)
    calls.answer = answer
    return calls


def test_first_start_shows_the_running_series(tmp_path, window, settings, dialogs):
    news = WhatsNew(window, make_info(tmp_path, "10.14.1"), CHANGELOG, settings=settings)
    assert news.show_if_new() is True
    rec = dialogs[-1].recorded
    assert rec["versions"] == ["10.14.1", "10.14.0"]
    assert rec["dont_show"] and not rec["show_all"]
    assert rec["title"] == "What's New in Demo App"
    assert "feature of 10.14.0" in rec["text"]
    assert news.dismissed_version() == ""  # closed normally: again next start
    assert news.show_if_new() is True
    assert len(dialogs) == 2


def test_dont_show_again_is_kept_until_the_next_minor_version(tmp_path, window, settings, dialogs):
    dialogs.answer["dont_show"] = True
    WhatsNew(window, make_info(tmp_path, "10.11.2"), CHANGELOG, settings=settings).show_if_new()
    assert settings.value(SETTINGS_KEY) == "10.11.2"
    dialogs.answer["dont_show"] = False

    # a patch release, and the same version again: quiet
    for version in ("10.11.2", "10.11.3"):
        assert WhatsNew(window, make_info(tmp_path, version), CHANGELOG, settings=settings).show_if_new() is False
    assert len(dialogs) == 1

    # skipped 10.12 and 10.13: their notes are shown too, newest first
    news = WhatsNew(window, make_info(tmp_path, "10.14.1"), CHANGELOG, settings=settings)
    assert news.is_due()
    assert news.show_if_new() is True
    assert dialogs[-1].recorded["versions"] == ["10.14.1", "10.14.0", "10.13.0", "10.12.0"]
    assert settings.value(SETTINGS_KEY) == "10.11.2"  # closed without the box: unchanged

    news.reset()
    assert news.dismissed_version() == ""


def test_settings_persist_across_settings_objects(tmp_path, window, dialogs):
    path = str(tmp_path / "persist.ini")
    dialogs.answer["dont_show"] = True
    WhatsNew(window, make_info(tmp_path, "10.12.0"), CHANGELOG,
             settings=QSettings(path, QSettings.IniFormat)).show_if_new()
    again = WhatsNew(window, make_info(tmp_path, "10.12.0"), CHANGELOG, settings=QSettings(path, QSettings.IniFormat))
    assert again.dismissed_version() == "10.12.0"
    assert not again.is_due()


def test_quiet_without_notes_unknown_version_or_env(tmp_path, window, settings, dialogs, monkeypatch):
    assert not WhatsNew(window, make_info(tmp_path, "10.14.1"), "", settings=settings).show_if_new()
    assert not WhatsNew(window, make_info(tmp_path, "10.14.1"), tmp_path / "missing.md", settings=settings).show_if_new()
    assert not WhatsNew(window, make_info(tmp_path, "0+unknown"), CHANGELOG, settings=settings).show_if_new()
    assert not WhatsNew(window, make_info(tmp_path, "9.0.0"), CHANGELOG, settings=settings).show_if_new()  # no notes
    monkeypatch.setenv(DISABLE_ENV, "1")
    assert not WhatsNew(window, make_info(tmp_path, "10.14.1"), CHANGELOG, settings=settings).show_if_new()
    assert dialogs == []


def test_changelog_from_a_file(tmp_path, window, settings, dialogs):
    path = tmp_path / "CHANGELOG.md"
    path.write_text(CHANGELOG, encoding="utf-8")
    assert WhatsNew(window, make_info(tmp_path, "10.13.0"), path, settings=settings).show_if_new()
    assert dialogs[-1].recorded["versions"] == ["10.13.0"]


def test_on_demand_shows_the_running_series_and_all_on_request(tmp_path, window, settings, dialogs):
    news = WhatsNew(window, make_info(tmp_path, "10.11.2"), CHANGELOG, settings=settings)
    settings.setValue(SETTINGS_KEY, "10.11.2")
    news.show()
    rec = dialogs[-1].recorded
    assert rec["versions"] == ["10.11.2", "10.11.0"]
    assert not rec["dont_show"]
    news.show(all_versions=True)
    assert dialogs[-1].recorded["versions"] == ["10.11.2", "10.11.0"]  # nothing older in the changelog
    assert settings.value(SETTINGS_KEY) == "10.11.2"

    news = WhatsNew(window, make_info(tmp_path, "10.13.0"), CHANGELOG, settings=settings)
    news.show()
    assert dialogs[-1].recorded["versions"] == ["10.13.0"]
    assert dialogs[-1].recorded["show_all"]
    news.show(all_versions=True)
    assert dialogs[-1].recorded["versions"] == ["10.13.0", "10.12.0", "10.11.2", "10.11.0"]


def test_show_all_box_switches_the_notes(tmp_path):
    releases = parse_changelog(CHANGELOG)
    dialog = WhatsNewDialog(make_info(tmp_path, "10.14.1"), releases[:2], all_releases=releases)
    assert "10.11.0" not in dialog.browser.toPlainText()
    dialog.show_all.setChecked(True)
    assert "feature of 10.11.0" in dialog.browser.toPlainText()
    assert dialog.browser.openExternalLinks()
    dialog.deleteLater()


def test_on_demand_without_notes_says_so(tmp_path, window, settings, dialogs, monkeypatch):
    told = []
    monkeypatch.setattr("sciwidgets.app.whats_new.show_information", lambda *a, **k: told.append(a))
    WhatsNew(window, make_info(tmp_path, "1.0.0"), tmp_path / "missing.md", settings=settings).show()
    assert told and dialogs == []


# ----- the Help menu -----
def test_help_menu_has_whats_new(tmp_path, window, settings, dialogs):
    help_ = AppHelp(window, make_info(tmp_path, "10.14.1"), changelog=CHANGELOG, settings=settings)
    ids = [item["id"] for item in help_.menu_items()]
    assert ids == ["help_whats_new", "help_updates", "sep", "help_about"]
    assert help_.handle("help_whats_new")
    assert dialogs[-1].recorded["versions"] == ["10.14.1", "10.14.0"]
    assert help_.whats_new.show_if_new()

    menu = QMenu()
    help_.add_to(menu)
    texts = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert texts[0] == "What's New"
    menu.actions()[0].trigger()
    assert len(dialogs) == 3


def test_help_menu_without_changelog_has_no_whats_new(tmp_path, window):
    help_ = AppHelp(window, make_info(tmp_path, "1.0.0"))
    assert help_.whats_new is None
    assert "help_whats_new" not in [item["id"] for item in help_.menu_items()]
    assert help_.handle("help_whats_new") is False
