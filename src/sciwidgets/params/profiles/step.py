"""Editor for a constant or a sequence of smoothed (tanh) steps between levels."""

from __future__ import annotations

import numbers
from typing import Any, Dict, Optional, Tuple

import numpy as np
from PySide6.QtWidgets import QWidget

from ...dialogs import AskResult, ask_question
from ...labels import MathLabel
from ..sliders import SpecialValue
from ._base import _merge_props, _ProfileWidgetBase, _use_latex


class StepProfileWidget(_ProfileWidgetBase):
    """Edit a constant or smoothed steps between N levels.

    The profile is ``f(x) = y^0 + sum_{i>=1} (y^i - y^{i-1}) / 2 *
    (1 + tanh((x - x0^i) / w^i))``: step i goes from level ``y^{i-1}`` to
    ``y^i`` around ``x0^i``. In asymmetric mode each step has a left width
    ``wl^i`` and a right width ``wr^i``. With "use xp" on, the steps are
    spaced regularly: ``x0^i = x0^1 + (i - 1) * xp``. With N = 1 the profile
    is the constant ``y^0``, which may also be +inf. ``evaluate_step(value, x)``
    computes the profile the value describes.

    The arrays ``x0``, ``w``, ``wl``, ``wr`` have N values like ``y``; index 0
    has no step and is not used.

    The description is that of ``PulseProfileWidget`` with ``"y"`` (levels)
    in place of ``"a"`` and without ``"same_a"``.

    The value is the constant level (a float) when N = 1, otherwise a mapping
    with ``y``, ``x0``, ``w``, ``wl``, ``wr``, ``xp``, ``arr_length``,
    ``current_idx``, ``symmetric``, ``same_w``, ``same_wl``, ``same_wr`` and
    ``use_xp``. ``set_value`` takes a number (N = 1) or a partial mapping;
    if ``y`` is given, N follows its length and the other arrays are trimmed
    or padded with their last value. The config is ``{key: slider config}``
    for ``y``, ``x0``, ``w``, ``wl``, ``wr`` and ``xp``.
    """

    _LEVEL_KEY = "y"

    def __init__(
            self,
            params_props: Optional[Dict[str, Any]] = None,
            parent: Optional[QWidget] = None,
            **props: Any,
    ) -> None:
        """Initialize the step editor.

        Args:
            params_props: Mapping that describes the sliders, check boxes and
                formula (see the class docstring).
            parent: Optional parent widget.
            **props: The same properties as keyword arguments, as the
                parameter panel passes them; merged into ``params_props``.
        """
        super().__init__(parent)

        params_props = _merge_props(params_props, props)
        self._applying_value = False
        self._init_common(params_props, "y")
        self._y_slider = self._level_slider
        self._constant_mode = (self._arr_length == 1)

        self._same_w_cb = self._make_checkbox(params_props.get("same_w", {}))
        self._same_wl_cb = self._make_checkbox(params_props.get("same_wl", {}))
        self._same_wr_cb = self._make_checkbox(params_props.get("same_wr", {}))
        self._use_xp_cb = self._make_checkbox(params_props.get("use_xp", {}))

        self._use_xp_label = MathLabel(self._make_use_xp_text())

        y = self._y_slider._label_text
        x0 = self._x0_slider._label_text
        f = params_props.get("f", "f")
        x = params_props.get("x", "x")
        self._f0 = MathLabel(fr"{f}({x}) = {y}")
        sum_ = r"\displaystyle\sum" if _use_latex() else r"\sum"
        self._f1 = MathLabel(
            fr"{f}({x}) = {y}^0 + {sum_}_{{i=1}}^{{N-1}}"
            fr"\frac{{{y}^i - {y}^{{i-1}}}}{{2}}\left(1 + \tanh\!\left(\frac{{{x}-{x0}^i}}{{w^i}}\right)\right)"
        )
        self._f_width = self._make_width_formula(x, x0)
        self._empty = QWidget()

        self._make_common_connections()

        self._make_layout(
            [(self._f0, 0), (self._f1, 0), (self._empty, 1), (self._f_width, 0)],
            [self._same_w_cb, self._same_wl_cb, self._same_wr_cb,
             self._use_xp_cb, self._use_xp_label],
        )
        self._on_arr_length_changed(self._arr_length)
        self._on_use_xp_changed()
        # As in Maxwell Bloch Studio: at the start a symmetric step's w is the mean of wl and wr.
        self._set_symmetric(self._symmetric)

    # ----- internal helpers -----
    def _make_use_xp_text(self) -> str:
        """Return the formula shown under the "use xp" check box."""
        x0 = self._x0_slider._label_text
        xp = self._xp_slider._label_text
        return rf"{x0}^i = {x0}^1 + (i-1) \times {xp}"

    def _row_is_blank(self, i: int) -> bool:
        """Level 0 has no step, so its centre and widths are shown as "-"."""
        return i == 0

    def _set_symmetric(self, symmetric: bool, from_sides: bool = True) -> None:
        """Switch between symmetric and asymmetric widths.

        Args:
            symmetric: Whether symmetric mode should be enabled.
            from_sides: When switching to symmetric mode, start w from the
                mean of wl and wr.
        """
        self._symmetric = symmetric
        self._widths_for_symmetric(symmetric, from_sides)
        self._update_visibility()

    def _set_constant_mode(self, constant_mode: bool) -> None:
        """Switch between constant (N = 1) and step (N > 1) modes."""
        self._constant_mode = constant_mode
        self._y_slider.set_special_value_allowed("+inf", constant_mode)
        self._update_visibility()

    def _update_slider_states(self) -> None:
        """Enable or disable the x0 and width sliders for the current index and mode."""
        idx = self._current_idx
        is_first = idx == 0

        self._w_slider.setDisabled(is_first)
        self._wl_slider.setDisabled(is_first)
        self._wr_slider.setDisabled(is_first)

        if is_first:
            self._x0_slider.setDisabled(True)
        elif idx == 1:
            self._x0_slider.setDisabled(False)
        else:
            self._x0_slider.setDisabled(self._use_xp)

    def _update_visibility(self) -> None:
        """Show or hide controls for the current constant and symmetric modes."""
        const = self._constant_mode
        sym = self._symmetric

        self._f0.setVisible(const)
        self._f1.setVisible(not const)
        for widget in (self._cb_box, self._x0_slider, self._xp_slider, self._symmetric_cb,
                       self._i_label, self._current_idx_combo, self._show_values_pb):
            widget.setVisible(not const)

        self._w_slider.setVisible(not const and sym)
        self._same_w_cb.setVisible(sym)
        for widget in (self._wl_slider, self._wr_slider, self._f_width, self._empty,
                       self._same_wl_cb, self._same_wr_cb):
            widget.setVisible(not const and not sym)
        self._refresh_layouts()

    def _update_periodic_x0(self) -> None:
        """Recompute x0^i = x0^1 + (i - 1) * xp for i >= 1 without emitting."""
        if self._arr_length < 2:
            return
        x0 = np.array(self._x0_slider.get_arr_values(), dtype=float)
        xp = self._xp_slider.get_value()
        x0[1:] = x0[1] + xp * np.arange(self._arr_length - 1)
        x0[0] = x0[1]
        self._x0_slider.set_arr_values(x0, idx=self._current_idx, default_preserve_mode="first")

    def _confirm_leave_special_value(self, arr_length: int) -> bool:
        """Ask before leaving constant mode while the level is infinite.

        Steps need finite levels, so increasing N from 1 while the level is
        +inf or -inf resets it to the slider's maximum or minimum. If the user
        cancels, N goes back to 1. ``set_value`` does not ask.

        Returns:
            ``True`` if the change may proceed.
        """
        sv = self._y_slider.get_special_value()
        if self._applying_value or not self._constant_mode or arr_length == 1 or sv is None:
            return True

        result = ask_question(
            "Infinite Value",
            f"The level is currently {sv}.",
            "Steps need finite levels, so it will be set to the slider's "
            f"{'maximum' if sv == '+inf' else 'minimum'}. Continue?",
            yes_btn_label="Continue",
            cancel_btn_label="Cancel",
            parent=self,
        )
        if result == AskResult.YES:
            self._replace_infinite_level(sv)
            return True

        self._arr_length_sb.blockSignals(True)
        try:
            self._arr_length_sb.setValue(1)
        finally:
            self._arr_length_sb.blockSignals(False)
        return False

    def _replace_infinite_level(self, sv: SpecialValue) -> None:
        """Replace the infinite constant level with the slider's range limit."""
        y = self._y_slider
        y.set_special_value_allowed(sv, False)
        levels = np.array(y.get_arr_values(), dtype=float)
        levels[0] = y.get_max_value() if sv == "+inf" else y.get_min_value()
        y.set_arr_values(levels)

    def _on_arr_length_changed(self, arr_length: int) -> None:
        """Handle a change of the number of levels (N = 1 is constant mode)."""
        if not self._confirm_leave_special_value(arr_length):
            return
        self._arr_length = arr_length
        self._set_current_idx_items(arr_length)
        self._set_sliders_arr_length(arr_length)
        self._set_constant_mode(arr_length == 1)
        self._update_slider_states()

    # ----- public API -----
    def get_current_span(self) -> Tuple[float, float, float]:
        """Return the centre and half-extents of the selected step.

        Returns:
            ``(x0, wl / 2, wr / 2)`` of the selected step, for highlighting it
            in a plot. Level 0 has no step: ``(x0^1, 0, 0)``, or ``(0, 0, 0)``
            when N = 1.
        """
        x0 = self._x0_slider.get_arr_values()
        i = self._current_idx
        if i == 0:
            return (x0[1] if self._arr_length > 1 else 0.0), 0.0, 0.0
        if self._symmetric:
            wl = wr = self._w_slider.get_arr_values()[i]
        else:
            wl = self._wl_slider.get_arr_values()[i]
            wr = self._wr_slider.get_arr_values()[i]
        return x0[i], wl / 2.0, wr / 2.0

    def _get_full_value_dict(self) -> Dict[str, Any]:
        """Return the value mapping, also when N = 1."""
        return {
            "y": self._y_slider.get_arr_values(),
            "x0": self._x0_slider.get_arr_values(),
            "w": self._w_slider.get_arr_values(),
            "wl": self._wl_slider.get_arr_values(),
            "wr": self._wr_slider.get_arr_values(),
            "xp": self._xp_slider.get_value(),
            "arr_length": self._arr_length,
            "current_idx": self._current_idx,
            "symmetric": self._symmetric_cb.isChecked(),
            "same_w": self._same_w_cb.isChecked(),
            "same_wl": self._same_wl_cb.isChecked(),
            "same_wr": self._same_wr_cb.isChecked(),
            "use_xp": self._use_xp,
        }

    def get_value(self) -> float | Dict[str, Any]:
        """Return the constant level (N = 1) or the value mapping (N > 1)."""
        if self._arr_length == 1:
            return float(self._y_slider.get_arr_values()[0])
        return self._get_full_value_dict()

    def _validate_value(self, values: float | Dict[str, Any]) -> Dict[str, Any]:
        """Turn a number or a partial mapping into a complete value mapping.

        A real number means constant mode (N = 1). A dictionary is merged with
        the current state; if ``y`` is given, ``arr_length`` follows its
        length, and every array is trimmed or padded to N values.

        Raises:
            TypeError: If ``values`` is neither a real number nor a dictionary.
            ValueError: If ``arr_length`` and the length of ``y`` disagree.
        """
        array_keys = ("y", "x0", "w", "wl", "wr")
        current = self._get_full_value_dict()

        def fit(arr: np.ndarray, n: int) -> np.ndarray:
            arr = np.asarray(arr, dtype=float)
            if arr.shape[0] >= n:
                return arr[:n].copy()
            pad_val = arr[-1] if arr.shape[0] > 0 else 0.0
            return np.concatenate([arr, np.full(n - arr.shape[0], pad_val)])

        if isinstance(values, numbers.Real) and not isinstance(values, bool):
            current["arr_length"] = 1
            current["y"] = np.array([float(values)])
            for k in array_keys[1:]:
                current[k] = fit(current[k], 1)
            return current

        if not isinstance(values, dict):
            raise TypeError(f"value must be a real number or dict, got {type(values).__name__}")

        for k in current:
            if k in values:
                current[k] = values[k]

        if "y" in values:
            n = len(values["y"])
            if "arr_length" in values and int(values["arr_length"]) != n:
                raise ValueError(f"arr_length={values['arr_length']} does not match len(y)={n}")
            current["arr_length"] = n
        n = int(current["arr_length"])

        for k in array_keys:
            current[k] = fit(current[k], n)
        return current

    def _apply_value(self, values: Dict[str, Any]) -> None:
        """Apply a validated value mapping without emitting or asking.

        Options are applied before the arrays so that the handlers converting
        data (symmetric mode, same values, spacing) cannot overwrite them.
        """
        old_state = self.blockSignals(True)
        self._applying_value = True
        try:
            self._arr_length_sb.setValue(values["arr_length"])
            self._symmetric_cb.setChecked(values["symmetric"])
            self._same_w_cb.setChecked(values["same_w"])
            self._same_wl_cb.setChecked(values["same_wl"])
            self._same_wr_cb.setChecked(values["same_wr"])
            self._use_xp_cb.setChecked(values["use_xp"])
            self._y_slider.set_arr_values(values["y"])
            self._x0_slider.set_arr_values(values["x0"])
            self._w_slider.set_arr_values(values["w"])
            self._wl_slider.set_arr_values(values["wl"])
            self._wr_slider.set_arr_values(values["wr"])
            self._xp_slider.set_value(values["xp"])
            self._set_current_idx(values["current_idx"])
        finally:
            self._applying_value = False
            self.blockSignals(old_state)
