"""Discrete parameter widget backed by a combo box."""

from __future__ import annotations

from typing import List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGridLayout, QWidget

from ..labels import MathLabel
from .base import ParameterWidgetBase


class ParameterComboBox(ParameterWidgetBase[str]):
    """Parameter widget that exposes a discrete choice through a combo box."""

    def __init__(
        self,
        label: str,
        items: List[str],
        parent: QWidget | None = None,
    ) -> None:
        """Initialize the parameter combo-box widget.

        Args:
            label: Parameter name displayed to the left of the combo box. An
                empty name ("") shows no name and keeps no room for one: the
                combo box starts at the left edge (its items name the choice,
                e.g. "Wavelength" / "Frequency").
            items: Ordered list of selectable string values.
            parent: Optional parent widget.
        """

        super().__init__(parent)

        self._label = MathLabel(f"{label}=" if label else "",
                                alignment=Qt.AlignRight | Qt.AlignVCenter)
        self._nameless = not label
        self._label.setVisible(not self._nameless)
        self._measured_name_width = 0 if self._nameless else self._label.sizeHint().width()
        combo = QComboBox(self)
        for v in items:
            combo.addItem(v)
        combo.activated.connect(self._on_activated)
        self._combo = combo
        self._last_value = combo.currentText()

        self._make_layout()

    def _make_layout(self) -> None:
        """Create and assign the grid layout used by this widget."""

        gl = QGridLayout(self)
        gl.setSpacing(0)
        gl.addWidget(self._label, 0, 0)
        gl.addWidget(self._combo, 0, 1)
        gl.setColumnStretch(0, 0)
        gl.setColumnStretch(1, 0)
        gl.setColumnStretch(2, 1)
        self._gl = gl
        self._update_layout()

    def _update_layout(self) -> None:
        """Reserve the effective name width for the label column."""

        self._gl.setColumnMinimumWidth(0, self._effective_name_width())

    def _effective_name_width(self) -> int:
        """No room for a name when there is none (not even the column's shared width)."""
        return 0 if self._nameless else super()._effective_name_width()

    def set_label(self, label: str) -> None:
        """Change the parameter name shown to the left (e.g. n(r) → n(x)).

        The panel re-aligns its column when the name gets wider or narrower.

        Args:
            label: New name, rendered as math like the one given at construction.
        """
        self._nameless = not label
        self._label.set_text(f"{label}=" if label else "")
        self._label.setVisible(not self._nameless)
        self._measured_name_width = 0 if self._nameless else self._label.sizeHint().width()
        self._update_layout()
        self.nameWidthChanged.emit(self._measured_name_width)

    def _on_activated(self, _index: int) -> None:
        """Emit the value after the user picks a different item."""
        value = self.get_value()
        if value != self._last_value:
            self._last_value = value
            self.valueChanged.emit(value)

    def items(self) -> List[str]:
        """Return the selectable texts in order."""
        return [self._combo.itemText(i) for i in range(self._combo.count())]

    def set_items(self, items: List[str], current: str | None = None) -> None:
        """Replace the selectable texts without emitting ``valueChanged``.

        The current text is kept when it is still in ``items``; otherwise
        ``current`` is selected, or the first item when ``current`` is not
        given or not in ``items``.

        Args:
            items: New ordered list of selectable string values.
            current: Text to select when the old value is gone.
        """
        items = list(items)
        if not items:
            raise ValueError("'items' must not be empty")
        old = self._combo.currentText()
        self._combo.blockSignals(True)
        try:
            self._combo.clear()
            for v in items:
                self._combo.addItem(v)
            if old in items:
                self._combo.setCurrentIndex(items.index(old))
            elif current is not None and current in items:
                self._combo.setCurrentIndex(items.index(current))
            else:
                self._combo.setCurrentIndex(0)
        finally:
            self._combo.blockSignals(False)
        self._last_value = self._combo.currentText()

    def get_value(self) -> str:
        """Return the currently selected combo-box text.

        Returns:
            Selected string value.
        """

        return self._combo.currentText()

    def _validate_value(self, value: str) -> str:
        """Validate a value before applying it to the combo box.

        Args:
            value: Proposed combo-box text.

        Returns:
            Validated combo-box text.

        Raises:
            TypeError: If ``value`` is not a string.
            ValueError: If no combo-box item matches ``value``.
        """

        if not isinstance(value, str):
            raise TypeError("'value' must be a string")
        if self._combo.findText(value) < 0:
            raise ValueError(f"No combo item found for text={value!r}")
        return value

    def _apply_value(self, value: str) -> None:
        """Apply a validated value by selecting the matching combo item.

        Args:
            value: Combo-box text to select.
        """
        self._combo.setCurrentIndex(self._combo.findText(value))
        self._last_value = value

