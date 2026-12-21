"""Parts shared by the pulse and step profile editors."""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLayout,
    QPushButton,
    QSpinBox,
    QStyle,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ...labels import MathLabel
from ...labels import math_label as _math_label
from ..base import ParameterWidgetBase
from ..sliders import FloatSlider, MultiVariableSlider

_TH = "padding:2px 12px 6px 0; text-align:left; border-bottom:1px solid #999;"
_TH_LAST = "padding:2px 0 6px 0; text-align:left; border-bottom:1px solid #999;"
_TD = "padding:2px 12px 2px 0; white-space:nowrap;"
_TD_LAST = "padding:2px 0 2px 0; white-space:nowrap;"


def _use_latex() -> bool:
    """Return whether math labels made now are rendered with LaTeX.

    Some formulas (``\\displaystyle``, ``array``) need full LaTeX; without it a
    simpler mathtext form is shown.
    """
    return _math_label._latex_enabled


def _make_box(layout: QLayout) -> QGroupBox:
    """Wrap a layout in an untitled group box.

    The box has the object name ``no_title``, so an app style sheet can remove
    the title margin with a ``QGroupBox#no_title`` rule.
    """
    box = QGroupBox("")
    box.setObjectName("no_title")
    box.setLayout(layout)
    return box


class _ProfileWidgetBase(ParameterWidgetBase):
    """Common machinery of ``PulseProfileWidget`` and ``StepProfileWidget``.

    Subclasses create the sliders (``_level_slider`` first, then ``_x0_slider``,
    ``_w_slider``, ``_wl_slider``, ``_wr_slider``, ``_xp_slider``), the check
    boxes and formula labels, and implement ``_update_slider_states``,
    ``_update_periodic_x0`` and the value methods.
    """

    _LEVEL_KEY = "a"
    """Value and config key of the first array (``"a"`` or ``"y"``)."""

    # ----- construction helpers -----
    def _init_common(self, params_props: Dict[str, Any], level_key: str) -> None:
        """Read the shared properties and create the shared controls.

        Args:
            params_props: Merged widget description.
            level_key: Key of the amplitude or level slider (``"a"`` or ``"y"``).
        """
        self._symmetric = params_props.get("symmetric", True)
        self._arr_length = params_props.get("arr_length", 1)
        self._current_idx = params_props.get("current_idx", 0)
        self._use_xp = params_props.get("use_xp", {}).get("checked", False)
        # False: no formula box (an app that shows the formula itself)
        self._show_formula = bool(params_props.get("show_formula", True))

        self._all_sliders: List[MultiVariableSlider | FloatSlider] = []
        self._level_slider = self._make_slider(params_props.get(level_key, {}))
        self._x0_slider = self._make_slider(params_props.get("x0", {}))
        self._w_slider = self._make_slider(params_props.get("w", {}))
        self._wl_slider = self._make_slider(params_props.get("wl", {}))
        self._wr_slider = self._make_slider(params_props.get("wr", {}))
        self._xp_slider = self._make_slider(params_props.get("xp", {}), "FloatSlider")

        self._show_values_pb = QPushButton("Show values")
        self._arr_length_sb = QSpinBox(minimum=1, maximum=100, value=self._arr_length)
        self._current_idx_combo = QComboBox()
        self._symmetric_cb = self._make_checkbox({"label": "Symmetric", "checked": self._symmetric})

    def _make_slider(
            self,
            props: Dict[str, Any],
            slider_type: str = "MultiVariableSlider",
    ) -> MultiVariableSlider | FloatSlider:
        """Create one slider used by the widget.

        Args:
            props: Slider property mapping.
            slider_type: ``"MultiVariableSlider"`` (one value per component) or
                ``"FloatSlider"`` (one value).

        Returns:
            Created slider instance.
        """
        common = dict(
            label=props.get("label", "None"),
            unit=props.get("unit", ""),
            min_val=props.get("min_val", 0.01),
            max_val=props.get("max_val", 1.0),
            val_fmt=props.get("val_fmt", "{:.3S}"),
            min_limit=props.get("min_limit", None),
            min_limit_inclusive=props.get("min_limit_inclusive", True),
            max_limit=props.get("max_limit", None),
            max_limit_inclusive=props.get("max_limit_inclusive", True),
            show_range=props.get("show_range", False),
            plain_from=props.get("plain_from", None),
        )
        if slider_type == "MultiVariableSlider":
            slider = MultiVariableSlider(
                html_label=props.get("html_label", "None"),
                init_vals=props.get("init_vals", np.array([1.0])),
                **common,
            )
        else:
            slider = FloatSlider(init_val=props.get("init_val", 1.0), **common)
        self._all_sliders.append(slider)
        return slider

    def _make_checkbox(self, props: Dict[str, Any]) -> QCheckBox:
        """Create one check box from ``{"label": ..., "checked": ...}``."""
        cb = QCheckBox(props.get("label", "None"), parent=self)
        cb.setChecked(props.get("checked", False))
        return cb

    def _make_width_formula(self, x: str, x0: str) -> MathLabel:
        """Return the label explaining ``w^i`` in asymmetric mode."""
        if _use_latex():
            return MathLabel(
                fr"w^i=\left\lbrace "
                fr"\begin{{array}}{{ll}}"
                fr"w_l^i \quad & {x}<{x0}^i"
                fr"\\ \rule{{0pt}}{{2.8ex}}"
                fr"w_r^i \quad & {x}>{x0}^i"
                fr"\end{{array}}"
                fr"\right."
            )
        return MathLabel(fr"w^i = w_l^i \;\; ({x} < {x0}^i), \quad w_r^i \;\; ({x} > {x0}^i)")

    def _refresh_layouts(self) -> None:
        """Lay out again after parts were shown or hidden.

        An editor that has never been on screen keeps the minimum size its
        layouts worked out before parts were hidden (e.g. the step formulas
        of N > 1 in constant mode), so a page or tab sized for it was much too
        tall. Activating every layout makes its size hint follow what is shown.
        """
        for widget in [self, *self.findChildren(QWidget)]:
            layout = widget.layout()
            if layout is not None:
                layout.activate()
        self.updateGeometry()

    def _make_layout(
            self,
            func_items: Iterable[Tuple[QWidget, int]],
            cb_widgets: Iterable[QWidget],
    ) -> None:
        """Create the four boxes: options, formula, sliders, check boxes.

        Args:
            func_items: ``(widget, stretch)`` pairs for the formula box.
            cb_widgets: Widgets of the check-box box, top to bottom.
        """
        sliders_layout = QVBoxLayout()
        sliders_layout.addStretch(1)
        for slider in self._all_sliders:
            sliders_layout.addWidget(slider, 0)
            sliders_layout.addStretch(1)

        func_layout = QVBoxLayout()
        func_layout.addStretch(1)
        for widget, stretch in func_items:
            func_layout.addWidget(widget, stretch)
        func_layout.addStretch(1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)
        btn_layout.addWidget(self._show_values_pb)
        btn_layout.addStretch(1)

        gl = QGridLayout()
        gl.setContentsMargins(0, 0, 0, 0)
        gl.setHorizontalSpacing(0)
        gl.addWidget(MathLabel("N=", alignment=Qt.AlignRight | Qt.AlignVCenter), 0, 0)
        gl.addWidget(self._arr_length_sb, 0, 1)
        self._i_label = MathLabel("i=", alignment=Qt.AlignRight | Qt.AlignVCenter)
        gl.addWidget(self._i_label, 1, 0)
        gl.addWidget(self._current_idx_combo, 1, 1)
        gl.setColumnStretch(2, 1)

        option_layout = QVBoxLayout()
        option_layout.addStretch(1)
        option_layout.addWidget(self._symmetric_cb)
        option_layout.addStretch(1)
        option_layout.addLayout(gl)
        option_layout.addStretch(1)
        option_layout.addLayout(btn_layout)
        option_layout.addStretch(1)

        cb_layout = QVBoxLayout()
        cb_layout.addStretch(1)
        for widget in cb_widgets:
            cb_layout.addWidget(widget, 0)
        cb_layout.addStretch(1)

        sliders_box = _make_box(sliders_layout)
        func_box = _make_box(func_layout)
        func_box.setVisible(self._show_formula)
        if not self._show_formula:              # the width rule the box would show
            self._symmetric_cb.setToolTip(
                "Off: the width is w_l before each centre and w_r after it.")
        self._cb_box = _make_box(cb_layout)
        option_box = _make_box(option_layout)

        h_layout = QHBoxLayout()
        h_layout.setContentsMargins(0, 0, 0, 0)
        h_layout.addWidget(option_box, 0)
        h_layout.addWidget(func_box, 0)
        h_layout.addWidget(sliders_box, 1)
        h_layout.addWidget(self._cb_box, 0)

        self.setContentsMargins(0, 0, 0, 0)
        self.setLayout(h_layout)
        self._update_sliders_name_width()
        self._update_sliders_value_width()
        self._refresh_layouts()

    def _make_common_connections(self) -> None:
        """Connect the signals shared by both editors."""
        for slider in self._all_sliders:
            slider.nameWidthChanged.connect(self._update_sliders_name_width)
            slider.valueWidthChanged.connect(self._update_sliders_value_width)
            slider.configChanged.connect(lambda: self.configChanged.emit(self.get_config()))
        self._level_slider.arrayChanged.connect(self._emit_value)
        self._w_slider.arrayChanged.connect(self._emit_value)
        self._wl_slider.arrayChanged.connect(self._emit_value)
        self._wr_slider.arrayChanged.connect(self._emit_value)
        self._x0_slider.arrayChanged.connect(self._on_x0_slider_changed)
        self._xp_slider.valueChanged.connect(self._on_xp_slider_changed)

        self._show_values_pb.clicked.connect(self._on_show_values_clicked)
        self._arr_length_sb.valueChanged.connect(self._on_arr_length_changed)
        self._current_idx_combo.currentIndexChanged.connect(self._on_current_idx_changed)
        self._symmetric_cb.checkStateChanged.connect(self._on_symmetric_changed)
        self._same_w_cb.checkStateChanged.connect(self._on_same_w_changed)
        self._same_wl_cb.checkStateChanged.connect(self._on_same_wl_changed)
        self._same_wr_cb.checkStateChanged.connect(self._on_same_wr_changed)
        self._use_xp_cb.checkStateChanged.connect(self._on_use_xp_changed)

    # ----- hooks for subclasses -----
    def _update_slider_states(self) -> None:
        """Enable or disable sliders for the current index and mode."""
        raise NotImplementedError

    def _update_periodic_x0(self) -> None:
        """Recompute the centres from the spacing ``xp`` without emitting."""
        raise NotImplementedError

    def _on_arr_length_changed(self, arr_length: int) -> None:
        """Handle a change of the number of components."""
        raise NotImplementedError

    def _row_is_blank(self, i: int) -> bool:
        """Return whether row ``i`` of the values table has no centre or width."""
        return False

    # ----- index and length -----
    def _set_current_idx(self, idx: int) -> None:
        """Select a component; ``idx`` is wrapped modulo the number of components."""
        self._current_idx = idx % self._arr_length
        self._current_idx_combo.setCurrentIndex(self._current_idx)

    def _set_current_idx_items(self, arr_length: int) -> None:
        """Rebuild the index combo box for ``arr_length`` components."""
        combo = self._current_idx_combo
        old_idx = self._current_idx

        combo.blockSignals(True)
        try:
            combo.clear()
            combo.addItems([str(i) for i in range(arr_length)])
        finally:
            combo.blockSignals(False)

        self._set_current_idx(old_idx if old_idx < arr_length else 0)

    def _set_sliders_arr_length(self, arr_length: int) -> None:
        """Give every array slider ``arr_length`` values; emit if a length changed."""
        length_changed = False
        for slider in self._all_sliders:
            if hasattr(slider, "get_arr_length"):
                if slider.get_arr_length() != arr_length:
                    length_changed = True
                    old_state = self.blockSignals(True)
                    try:
                        slider.set_arr_length(arr_length)
                    finally:
                        self.blockSignals(old_state)

        if length_changed:
            if self._use_xp:
                self._update_periodic_x0()
            self._update_sliders_value_width()
            self.valueChanged.emit(self.get_value())

    # ----- values dialog -----
    def _values_as_html(self) -> str:
        """Return an HTML table of all values, the current component highlighted."""
        sym = self._symmetric
        head = [f'<th style="{_TH}">i</th>',
                f'<th style="{_TH}">{self._level_slider.html_label}</th>',
                f'<th style="{_TH}">{self._x0_slider.html_label}</th>']
        if sym:
            head.append(f'<th style="{_TH_LAST}">{self._w_slider.html_label}</th>')
        else:
            head.append(f'<th style="{_TH}">{self._wl_slider.html_label}</th>')
            head.append(f'<th style="{_TH_LAST}">{self._wr_slider.html_label}</th>')
        rows = ["<tr>" + "".join(head) + "</tr>"]

        hl = self.palette().color(QPalette.AlternateBase).name()
        for i in range(self._arr_length):
            level = self._level_slider.get_value_text(i)
            if self._row_is_blank(i):
                x0 = w = wl = wr = "-"
            else:
                x0 = self._x0_slider.get_value_text(i)
                w = self._w_slider.get_value_text(i)
                wl = self._wl_slider.get_value_text(i)
                wr = self._wr_slider.get_value_text(i)

            current = i == self._current_idx
            row_style = f' style="background-color:{hl};"' if current else ""
            current_text = ' <span style="color:#888;">&larr; current</span>' if current else ""

            cells = [f'<td style="{_TD}" align="left">{i}:</td>',
                     f'<td style="{_TD}"><b>{level}</b></td>',
                     f'<td style="{_TD}"><b>{x0}</b></td>']
            if sym:
                cells.append(f'<td style="{_TD_LAST}"><b>{w}</b>{current_text}</td>')
            else:
                cells.append(f'<td style="{_TD}"><b>{wl}</b></td>')
                cells.append(f'<td style="{_TD_LAST}"><b>{wr}</b>{current_text}</td>')
            rows.append(f"<tr{row_style}>" + "".join(cells) + "</tr>")

        return f'<table cellspacing="0" cellpadding="0">{"".join(rows)}</table>'

    def _on_show_values_clicked(self) -> None:
        """Open a read-only dialog with the values of all components."""
        dlg = QDialog(self)
        dlg.setWindowTitle("Values")

        text_box = QTextEdit(dlg)
        text_box.setReadOnly(True)
        text_box.setAcceptRichText(True)
        text_box.setHtml(self._values_as_html())

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok, parent=dlg)
        btn_box.accepted.connect(dlg.accept)

        layout = QVBoxLayout(dlg)
        layout.addWidget(text_box)
        layout.addWidget(btn_box)

        doc = text_box.document()
        doc.adjustSize()

        doc_w = int(doc.idealWidth())
        frame_w = 2 * text_box.frameWidth()
        margins = text_box.contentsMargins().left() + text_box.contentsMargins().right()
        scrollbar_w = text_box.style().pixelMetric(QStyle.PM_ScrollBarExtent)

        dlg.resize(doc_w + frame_w + margins + scrollbar_w + 30, min(700, 140 + 22 * self._arr_length))
        dlg.exec()

    # ----- slider widths -----
    def _update_sliders_name_width(self) -> None:
        """Give all sliders the width of the widest name."""
        name_w = max(slider.get_name_width() for slider in self._all_sliders)
        for slider in self._all_sliders:
            slider.set_name_width(name_w)

    def _update_sliders_value_width(self) -> None:
        """Give all sliders the width of the widest value."""
        val_w = max(slider.get_value_width() for slider in self._all_sliders)
        for slider in self._all_sliders:
            slider.set_value_width(val_w)

    # ----- user actions -----
    def _emit_value(self, *_args: Any) -> None:
        """Report the current value (a slider array changed)."""
        self.valueChanged.emit(self.get_value())

    def _on_x0_slider_changed(self) -> None:
        """Handle a change of the centres."""
        if self._use_xp:
            self._update_periodic_x0()
        self.valueChanged.emit(self.get_value())

    def _on_xp_slider_changed(self, _value: float) -> None:
        """Recompute the centres from the new spacing."""
        self._update_periodic_x0()
        self.valueChanged.emit(self.get_value())

    def _on_symmetric_changed(self) -> None:
        """Handle toggling between symmetric and asymmetric widths."""
        self._set_symmetric(self._symmetric_cb.isChecked())
        self.valueChanged.emit(self.get_value())

    def _on_current_idx_changed(self, idx: int) -> None:
        """Handle the selection of another component."""
        self._current_idx = idx
        self._update_slider_states()
        for slider in self._all_sliders:
            if hasattr(slider, "set_index"):
                slider.set_index(idx)
        self.valueChanged.emit(self.get_value())

    def _on_same_w_changed(self) -> None:
        """Handle toggling one width for all components."""
        self._w_slider.set_use_same_values(self._same_w_cb.isChecked())
        self.valueChanged.emit(self.get_value())

    def _on_same_wl_changed(self) -> None:
        """Handle toggling one left width for all components."""
        self._wl_slider.set_use_same_values(self._same_wl_cb.isChecked())
        self.valueChanged.emit(self.get_value())

    def _on_same_wr_changed(self) -> None:
        """Handle toggling one right width for all components."""
        self._wr_slider.set_use_same_values(self._same_wr_cb.isChecked())
        self.valueChanged.emit(self.get_value())

    def _on_use_xp_changed(self) -> None:
        """Handle switching regular spacing of the centres on or off."""
        checked = self._use_xp_cb.isChecked()
        self._use_xp = checked
        self._update_slider_states()
        self._xp_slider.setDisabled(not checked)
        self._use_xp_label.setDisabled(not checked)
        if checked:
            self._update_periodic_x0()
        self.valueChanged.emit(self.get_value())

    # ----- config -----
    def get_config(self) -> Dict[str, Any]:
        """Return the configuration of every slider.

        Returns:
            ``{key: slider config}`` for the level or amplitude key, ``"x0"``,
            ``"w"``, ``"wl"``, ``"wr"`` and ``"xp"``.
        """
        return {
            self._LEVEL_KEY: self._level_slider.get_config(),
            "x0": self._x0_slider.get_config(),
            "w": self._w_slider.get_config(),
            "wl": self._wl_slider.get_config(),
            "wr": self._wr_slider.get_config(),
            "xp": self._xp_slider.get_config(),
        }

    def _apply_config(self, config: Dict[str, Any]) -> None:
        """Apply a validated configuration (keys as in ``get_config``)."""
        self._level_slider.set_config(config[self._LEVEL_KEY])
        self._x0_slider.set_config(config["x0"])
        self._w_slider.set_config(config["w"])
        self._wl_slider.set_config(config["wl"])
        self._wr_slider.set_config(config["wr"])
        self._xp_slider.set_config(config["xp"])

    def _set_symmetric(self, symmetric: bool, from_sides: bool = True) -> None:
        """Switch between symmetric and asymmetric widths (see subclasses)."""
        raise NotImplementedError

    def _widths_for_symmetric(self, symmetric: bool, from_sides: bool) -> None:
        """Carry widths and same-width options over when the mode changes.

        Args:
            symmetric: The new mode.
            from_sides: Entering symmetric mode, start ``w`` from the mean of
                ``wl`` and ``wr``; ``False`` keeps ``w``.
        """
        if symmetric:
            if from_sides:
                wl = self._wl_slider.get_arr_values()
                wr = self._wr_slider.get_arr_values()
                self._w_slider.set_arr_values((wl + wr) / 2.0, idx=self._current_idx)
            self._same_w_cb.setChecked(self._same_wl_cb.isChecked() and self._same_wr_cb.isChecked())
        else:
            w = self._w_slider.get_arr_values()
            self._wl_slider.set_arr_values(w, idx=self._current_idx)
            self._wr_slider.set_arr_values(w, idx=self._current_idx)
            s_w = self._same_w_cb.isChecked()
            self._same_wl_cb.setChecked(s_w)
            self._same_wr_cb.setChecked(s_w)


def _merge_props(params_props: Optional[Dict[str, Any]], props: Dict[str, Any]) -> Dict[str, Any]:
    """Merge the description given as a mapping and as keyword arguments."""
    return {**(params_props or {}), **props}
