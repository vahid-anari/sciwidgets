"""Boolean parameter widget backed by a checkbox with an optional state label."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QStackedWidget, QWidget

from ..labels import MathLabel
from .base import ParameterWidgetBase


class ParameterToggle(ParameterWidgetBase[bool]):
    """Parameter widget with a checkbox and an optional state-dependent label.

    The checkbox starts at the left edge and the label follows its text; spare width
    stays empty on the right. The toggle has no name column, so it does not take part
    in the name-width alignment of a column.
    """

    def __init__(
            self,
            text: str,
            label_on: str | None = None,
            label_off: str | None = None,
            checked: bool = True,
            math_text: str | None = None,
            parent: QWidget | None = None,
    ) -> None:
        """Initialize the toggle widget.

        Args:
            text: Checkbox text (plain).
            label_on: Label shown when the checkbox is checked. ``None`` shows
                nothing in that state.
            label_off: Label shown when the checkbox is unchecked. ``None``
                shows nothing in that state.
            checked: Initial checked state.
            math_text: Math (LaTeX) shown right after ``text``, e.g.
                ``"T = \\tau_R"``; clicking it toggles the box like its text.
                ``None`` (default) shows none.
            parent: Optional parent widget.
        """

        super().__init__(parent)

        self._check = QCheckBox(text, self)
        self._check.setChecked(checked)
        self._math = MathLabel(math_text or "", alignment=Qt.AlignLeft | Qt.AlignVCenter,
                               fix_size=True)
        self._math.setVisible(bool(math_text))
        self._math.mousePressEvent = self._on_math_pressed
        self._stack: QStackedWidget | None = None
        if label_on is not None or label_off is not None:
            self._stack = QStackedWidget(self)
            align = Qt.AlignLeft | Qt.AlignVCenter
            for lbl in (label_off, label_on):  # index 0 = off, 1 = on
                self._stack.addWidget(
                    MathLabel(lbl, alignment=align, fix_size=True) if lbl is not None else QWidget()
                )
            self._stack.setCurrentIndex(int(checked))

        self._check.toggled.connect(self._sync_label)
        self._check.clicked.connect(self._on_clicked)

        self._make_layout()

    def _make_layout(self) -> None:
        """Create the row: [checkbox | label | stretch], with the style's spacing between them."""

        gl = QHBoxLayout(self)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.addWidget(self._check, 0, Qt.AlignVCenter)
        gl.addWidget(self._math, 0, Qt.AlignLeft | Qt.AlignVCenter)
        if self._stack is not None:
            gl.addWidget(self._stack, 0, Qt.AlignLeft | Qt.AlignVCenter)
        gl.addStretch(1)
        self._gl = gl

    def set_text(self, text: str, math_text: str | None = None) -> None:
        """Change the box's text (plain) and the math after it (``None``: none).

        Args:
            text: New checkbox text.
            math_text: New math text, or ``None`` to show none.
        """
        self._check.setText(text)
        if math_text:
            self._math.set_text(math_text)
        self._math.setVisible(bool(math_text))

    def _on_math_pressed(self, event) -> None:
        """A click on the math text toggles the box, as a click on its text does."""
        if self.isEnabled() and event.button() == Qt.LeftButton:
            self._check.click()

    def _sync_label(self, state: bool) -> None:
        """Show the label for the current state (any change)."""
        if self._stack is not None:
            self._stack.setCurrentIndex(int(state))

    def _on_clicked(self, state: bool) -> None:
        """Emit the new value after a user click."""
        self.valueChanged.emit(state)

    def get_value(self) -> bool:
        """Return whether the checkbox is checked.

        Returns:
            Current checked state.
        """

        return self._check.isChecked()

    def _validate_value(self, value: bool) -> bool:
        """Validate a value before applying it.

        Args:
            value: Proposed checked state.

        Returns:
            Validated checked state.

        Raises:
            TypeError: If ``value`` is not a bool.
        """

        if not isinstance(value, bool):
            raise TypeError("'value' must be a bool")
        return value

    def _apply_value(self, value: bool) -> None:
        """Apply a validated value to the checkbox.

        The label follows automatically through the ``toggled`` signal.

        Args:
            value: Checked state to apply.
        """

        self._check.setChecked(value)

