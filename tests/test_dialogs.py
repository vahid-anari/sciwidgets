"""sciwidgets.dialogs: details behind a message, and an InfoDialog whose text changes."""

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtGui import QGuiApplication

from sciwidgets.dialogs import (
    DialogIcon,
    InfoDialog,
    MessageDialog,
    message_dialogs,
    show_critical,
)

TRACEBACK = 'Traceback (most recent call last):\n  File "x.py", line 3, in <module>\nValueError: <bad> & "worse"'


def close(*widgets):
    for w in widgets:
        w.close()
        w.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)


def test_message_without_details_has_no_button():
    dlg = MessageDialog("Error", "It failed.", icon=DialogIcon.CRITICAL)
    assert dlg.details_btn is None and dlg.details() == ""
    close(dlg)


def test_details_window_shows_plain_text_and_copies():
    dlg = MessageDialog("Solve Failed", "The solver stopped.", icon=DialogIcon.CRITICAL, details=TRACEBACK)
    assert dlg.details_btn is not None and dlg.details_btn.text() == "Details…"
    assert not dlg.details_btn.autoDefault()  # Enter still means OK
    info = dlg.details_dialog()
    assert info.windowTitle() == "Solve Failed — Details"
    assert info._browser.toPlainText() == TRACEBACK  # HTML characters shown as written
    info._copy_to_clipboard()
    assert QGuiApplication.clipboard().text() == TRACEBACK
    close(info, dlg)


def test_details_button_opens_the_window(monkeypatch):
    opened = []
    monkeypatch.setattr(InfoDialog, "exec", lambda self: opened.append(self._browser.toPlainText()) or 0)
    dlg = MessageDialog("Error", "It failed.", details="line 1\nline 2")
    dlg.details_btn.click()
    assert opened == ["line 1\nline 2"]
    close(dlg)


def test_show_critical_passes_details(monkeypatch):
    shown = []
    monkeypatch.setattr(message_dialogs.MessageDialog, "exec", lambda self: shown.append(self.details()) or 0)
    show_critical("Error", "It failed.", details=TRACEBACK)
    show_critical("Error", "It failed.")
    assert shown == [TRACEBACK, ""]


def test_info_dialog_set_html_keeps_scroll_position():
    rows = "".join(f"<p>row {i}</p>" for i in range(200))
    dlg = InfoDialog("Derived Scales", rows)
    dlg.resize(420, 260)
    dlg.show()
    QCoreApplication.processEvents()
    bar = dlg._browser.verticalScrollBar()
    assert bar.maximum() > 0
    bar.setValue(bar.maximum() // 2)
    kept = bar.value()
    new = rows.replace("row 7<", "row seven<")
    dlg.set_html(new)
    assert dlg.html() == new
    assert "row seven" in dlg._browser.toPlainText()
    assert bar.value() == kept
    dlg.set_html("<p>short</p>")  # shorter text: the position is clamped, no error
    assert bar.value() == bar.maximum()
    close(dlg)
