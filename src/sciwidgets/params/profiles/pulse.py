"""Editor for a sum of sech² pulses (amplitude, centre and width of each)."""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np
from PySide6.QtWidgets import QWidget

from ...labels import MathLabel
from ._base import _merge_props, _ProfileWidgetBase, _use_latex


class PulseProfileWidget(_ProfileWidgetBase):
    """Edit a sum of N sech² pulses.

    The profile is ``f(x) = sum_i a^i sech²((x - x0^i) / w^i)``; in asymmetric
    mode each pulse has a left width ``wl^i`` (``x < x0^i``) and a right width
    ``wr^i`` (``x > x0^i``). With "use xp" on, the centres are spaced
    regularly: ``x0^i = x0^0 + i * xp``. ``evaluate_pulse(value, x)`` computes
    the profile the value describes.

    The description (a mapping, or the same keys as keyword arguments, as the
    parameter panel passes them):

    * ``"f"``, ``"x"``: names of the function and its variable in the formula
      (LaTeX; default ``"f"`` and ``"x"``).
    * ``"show_formula"`` (bool, default ``True``): ``False`` leaves out the
      formula box, for an app that shows the formula itself (the Symmetric box's
      tooltip then explains the left and right widths).
    * ``"a"``, ``"x0"``, ``"w"``, ``"wl"``, ``"wr"``: ``MultiVariableSlider``
      properties (``label``, ``html_label``, ``unit``, ``min_val``,
      ``max_val``, ``init_vals``, ``val_fmt``, ``min_limit``,
      ``min_limit_inclusive``, ``max_limit``, ``max_limit_inclusive``,
      ``show_range``).
    * ``"xp"``: ``FloatSlider`` properties of the spacing (``init_val``
      instead of ``init_vals``, no ``html_label``).
    * ``"symmetric"`` (bool), ``"arr_length"`` (N), ``"current_idx"``.
    * ``"same_a"``, ``"same_w"``, ``"same_wl"``, ``"same_wr"``, ``"use_xp"``:
      check boxes as ``{"label": ..., "checked": ...}``.

    The value is a mapping with the arrays ``a``, ``x0``, ``w``, ``wl``,
    ``wr`` (N values each), ``xp``, ``arr_length``, ``current_idx`` and the
    options ``symmetric``, ``same_a``, ``same_w``, ``same_wl``, ``same_wr``,
    ``use_xp``. ``set_value`` takes a partial mapping; missing keys keep their
    current values. The config is ``{key: slider config}`` for ``a``, ``x0``,
    ``w``, ``wl``, ``wr`` and ``xp``.
    """

    _LEVEL_KEY = "a"

    def __init__(
            self,
            params_props: Optional[Dict[str, Any]] = None,
            parent: Optional[QWidget] = None,
            **props: Any,
    ) -> None:
        """Initialize the pulse editor.

        Args:
            params_props: Mapping that describes the sliders, check boxes and
                formula (see the class docstring).
            parent: Optional parent widget.
            **props: The same properties as keyword arguments, as the
                parameter panel passes them; merged into ``params_props``.
        """
        super().__init__(parent)

        params_props = _merge_props(params_props, props)
        self._init_common(params_props, "a")
        self._a_slider = self._level_slider

        self._same_a_cb = self._make_checkbox(params_props.get("same_a", {}))
        self._same_w_cb = self._make_checkbox(params_props.get("same_w", {}))
        self._same_wl_cb = self._make_checkbox(params_props.get("same_wl", {}))
        self._same_wr_cb = self._make_checkbox(params_props.get("same_wr", {}))
        self._use_xp_cb = self._make_checkbox(params_props.get("use_xp", {}))

        self._use_xp_label = MathLabel(self._make_use_xp_text())

        a = self._a_slider._label_text
        x0 = self._x0_slider._label_text
        f = params_props.get("f", "f")
        x = params_props.get("x", "x")
        sum_ = r"\displaystyle\sum" if _use_latex() else r"\sum"
        self._f1 = MathLabel(
            fr"{f}({x})={sum_}_{{i=0}}^{{N-1}}"
            fr"{a}^i\;\mathrm{{sech}}^2\!\left(\frac{{{x}-{x0}^i}}{{w^i}}\right)"
        )
        self._f_width = self._make_width_formula(x, x0)
        self._empty = QWidget()

        self._make_common_connections()
        self._same_a_cb.checkStateChanged.connect(self._on_same_a_changed)

        self._on_arr_length_changed(self._arr_length)
        self._on_use_xp_changed()
        # at the start a symmetric pulse keeps its own w (w.init_vals), not the mean of wl and wr
        self._set_symmetric(self._symmetric, from_sides=False)
        self._make_layout(
            [(self._f1, 0), (self._empty, 1), (self._f_width, 0)],
            [self._same_a_cb, self._same_w_cb, self._same_wl_cb, self._same_wr_cb,
             self._use_xp_cb, self._use_xp_label],
        )

    # ----- internal helpers -----
    def _make_use_xp_text(self) -> str:
        """Return the formula shown under the "use xp" check box."""
        x0 = self._x0_slider._label_text
        xp = self._xp_slider._label_text
        return rf"{x0}^i = {x0}^0 + i \times {xp}"

    def _set_symmetric(self, symmetric: bool, from_sides: bool = True) -> None:
        """Switch between symmetric and asymmetric widths.

        Args:
            symmetric: Whether symmetric mode should be enabled.
            from_sides: When switching to symmetric mode, start w from the mean
                of wl and wr (as when the user ticks Symmetric); ``False``
                keeps w as it is (at the start).
        """
        self._symmetric = symmetric
        self._widths_for_symmetric(symmetric, from_sides)
        self._same_w_cb.setVisible(symmetric)
        self._w_slider.setVisible(symmetric)
        for widget in (self._f_width, self._empty, self._same_wl_cb, self._same_wr_cb,
                       self._wl_slider, self._wr_slider):
            widget.setVisible(not symmetric)
        self._refresh_layouts()

    def _update_slider_states(self) -> None:
        """Enable the x0 slider, except for i > 0 while the centres are spaced by xp."""
        if self._current_idx == 0:
            self._x0_slider.setDisabled(False)
        else:
            self._x0_slider.setDisabled(self._use_xp)

    def _update_periodic_x0(self) -> None:
        """Recompute x0^i = x0^0 + i * xp without emitting."""
        x0 = np.array(self._x0_slider.get_arr_values(), dtype=float)
        xp = self._xp_slider.get_value()
        x0 = x0[0] + xp * np.arange(self._arr_length)
        self._x0_slider.set_arr_values(x0, idx=self._current_idx, default_preserve_mode="first")

    def _on_arr_length_changed(self, arr_length: int) -> None:
        """Handle a change of the number of pulses."""
        self._arr_length = arr_length
        self._set_current_idx_items(arr_length)
        self._set_sliders_arr_length(arr_length)

    def _on_same_a_changed(self) -> None:
        """Handle toggling one amplitude for all pulses."""
        self._a_slider.set_use_same_values(self._same_a_cb.isChecked())
        self.valueChanged.emit(self.get_value())

    # ----- public API -----
    def get_current_span(self) -> Tuple[float, float, float]:
        """Return the centre and half-extents of the selected pulse.

        Returns:
            ``(x0, wl / 2, wr / 2)`` of the selected pulse, for highlighting
            it in a plot; the half-extents are 0 for a zero amplitude.
        """
        i = self._current_idx
        x0 = self._x0_slider.get_arr_values()[i]
        a = self._a_slider.get_arr_values()[i]
        if a == 0:
            wl = wr = 0
        elif self._symmetric:
            wl = wr = self._w_slider.get_arr_values()[i]
        else:
            wl = self._wl_slider.get_arr_values()[i]
            wr = self._wr_slider.get_arr_values()[i]
        return x0, wl / 2.0, wr / 2.0

    def get_value(self) -> Dict[str, Any]:
        """Return the arrays, the spacing, N, the selected index and the options."""
        return {
            "a": self._a_slider.get_arr_values(),
            "x0": self._x0_slider.get_arr_values(),
            "w": self._w_slider.get_arr_values(),
            "wl": self._wl_slider.get_arr_values(),
            "wr": self._wr_slider.get_arr_values(),
            "xp": self._xp_slider.get_value(),
            "arr_length": self._arr_length,
            "current_idx": self._current_idx,
            "symmetric": self._symmetric_cb.isChecked(),
            "same_a": self._same_a_cb.isChecked(),
            "same_w": self._same_w_cb.isChecked(),
            "same_wl": self._same_wl_cb.isChecked(),
            "same_wr": self._same_wr_cb.isChecked(),
            "use_xp": self._use_xp,
        }

    def _validate_value(self, values: Dict[str, Any]) -> Dict[str, Any]:
        """Complete a partial value mapping with the current values.

        Raises:
            TypeError: If ``values`` is not a dictionary.
        """
        if not isinstance(values, dict):
            raise TypeError(f"value must be dict, got {type(values).__name__}")
        return {k: values.get(k, v) for k, v in self.get_value().items()}

    def _apply_value(self, values: Dict[str, Any]) -> None:
        """Apply a validated value mapping without emitting.

        Options are applied before the arrays so that the handlers converting
        data (symmetric mode, same values, spacing) cannot overwrite them.
        """
        old_state = self.blockSignals(True)
        try:
            self._arr_length_sb.setValue(values["arr_length"])
            self._symmetric_cb.setChecked(values["symmetric"])
            self._same_a_cb.setChecked(values["same_a"])
            self._same_w_cb.setChecked(values["same_w"])
            self._same_wl_cb.setChecked(values["same_wl"])
            self._same_wr_cb.setChecked(values["same_wr"])
            self._use_xp_cb.setChecked(values["use_xp"])
            self._a_slider.set_arr_values(values["a"])
            self._x0_slider.set_arr_values(values["x0"])
            self._w_slider.set_arr_values(values["w"])
            self._wl_slider.set_arr_values(values["wl"])
            self._wr_slider.set_arr_values(values["wr"])
            self._xp_slider.set_value(values["xp"])
            self._set_current_idx(values["current_idx"])
        finally:
            self.blockSignals(old_state)
