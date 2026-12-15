"""Text and scalar parameter widget backed by a line edit."""

from __future__ import annotations

import math
import numbers
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import QWidget, QGridLayout

from ..formatting import pretty_sci_text
from ..labels import MathComboBox, MathLabel
from .base import ParameterWidgetBase
from .numeric_line_edit import NumericLineEdit, SciNumberValidator

Num = Union[int, float]

_LIMIT_REL_TOL = 1e-12
"""A typed number this close to a limit (relative) counts as the limit itself: 3 in
units of 0.1 is 0.30000000000000004, which must not fail a limit of 0.3."""
_UNIT_GAP = 4
"""Pixels between the field and a unit combo box (a unit label brings its own padding)."""


@dataclass
class _Unit:
    """One selectable unit: its LaTeX text, its size in the base unit, and its key."""
    label: str
    scale: float
    key: str


@dataclass
class _Choice:
    """One selectable name: what the field holds and how it relates to the base quantity."""
    key: Any
    label: str
    units: Optional[List[_Unit]]          # None: no unit combo box for this name
    own_units: bool                       # units given for this name (not the widget's shared list)
    unit: str                             # fixed unit shown when there are no unit choices
    to_base: Optional[Callable[[float], float]]
    from_base: Optional[Callable[[float], float]]


def _reciprocal(k: float) -> Callable[[float], float]:
    """Return ``v -> k / v``, with ``k / 0 = inf`` and ``k / inf = 0`` (ν = c/λ, A = 1/τ)."""
    def convert(v: float) -> float:
        if v == 0:
            return math.inf
        return k / v
    return convert


def _tidy(value: float) -> float:
    """Round a converted number to 15 significant digits: 4.4900000000000002 is 4.49."""
    return float(f"{value:.15g}") if math.isfinite(value) else value


def _parse_units(unit_choices: Any, where: str) -> List[_Unit]:
    """Check a ``unit_choices`` value and return it as a list of units."""
    if isinstance(unit_choices, (str, bytes, Mapping)) or not isinstance(unit_choices, Sequence):
        raise TypeError(f"{where} must be a sequence of (latex, scale) pairs")
    units: List[_Unit] = []
    for item in unit_choices:
        if isinstance(item, Mapping):
            unknown = set(item) - {"label", "scale", "key"}
            if unknown or "label" not in item or "scale" not in item:
                raise TypeError(f"{where}: a unit needs 'label' and 'scale' (and may have 'key'), got {dict(item)!r}")
            label, scale, key = item["label"], item["scale"], item.get("key", item["label"])
        elif isinstance(item, Sequence) and not isinstance(item, (str, bytes)) and len(item) in (2, 3):
            label, scale = item[0], item[1]
            key = item[2] if len(item) == 3 else label
        else:
            raise TypeError(f"{where}: a unit is (latex, scale) or (latex, scale, key), got {item!r}")
        if not isinstance(label, str) or not label:
            raise TypeError(f"{where}: the unit text must be a non-empty string, got {label!r}")
        if not isinstance(key, str):
            raise TypeError(f"{where}: the unit key must be a string, got {key!r}")
        if isinstance(scale, bool) or not isinstance(scale, numbers.Real) or not (0 < scale < math.inf):
            raise ValueError(f"{where}: the scale of unit {key!r} must be a positive number, got {scale!r}")
        if any(u.key == key for u in units):
            raise ValueError(f"{where}: unit key {key!r} is used twice")
        units.append(_Unit(label, float(scale), key))
    return units


class _ShownValidator(SciNumberValidator):
    """Number syntax as usual; the range is asked from the parameter widget.

    The text the field shows for the current value is always acceptable, also
    when its rounding lies outside a limit or it reads "inf".
    """

    def __init__(self, edit: "_ShownNumberEdit") -> None:
        super().__init__(value_is_int=False, text_to_format_value=edit._text_to_formated_value, parent=edit)
        self._edit = edit

    def validate(self, s: str, pos: int):
        if s.strip() == self._edit.shown_text():
            return (QValidator.Acceptable, s, pos)
        state, s, pos = super().validate(s, pos)
        if state == QValidator.Acceptable and not self._edit._in_range(self._text_to_format_value(s.strip())):
            state = QValidator.Intermediate
        return (state, s, pos)


class _ShownNumberEdit(NumericLineEdit):
    """Number field of a parameter shown in a chosen unit (or as another quantity).

    It only shows and reads the number in the chosen unit; the parameter
    widget keeps the value itself and decides which typed numbers are allowed
    (``accepts``), since the limits are those of the base quantity.
    """

    def __init__(self, accepts: Callable[[float], bool], non_negative: bool, **kwargs) -> None:
        self._accepts = accepts
        self._shown_text = ""
        self._message_limits: Tuple[Optional[float], Optional[float], bool, bool] = (None, None, True, True)
        # For the field's width only: the unit changes the limits, not the sign.
        super().__init__(init_val=0.0, min_limit=0.0 if non_negative else None, **kwargs)

    def shown_text(self) -> str:
        """Return the text shown for the current value."""
        return self._shown_text

    def show_value(self, value: float) -> None:
        """Show a number (rounded to the format) without any range check."""
        self._last_value = self._value_to_formated_value(value)
        self._shown_text = self._value_to_text(self._last_value)
        self._set_invalid_property(False)
        self._set_text_safely(self._shown_text)

    def set_message_limits(self, lo: Optional[float], hi: Optional[float],
                           lo_inclusive: bool, hi_inclusive: bool) -> None:
        """Set the limits, in the shown unit, named in the invalid-input warning."""
        self._message_limits = (lo, hi, lo_inclusive, hi_inclusive)

    def _make_validator(self) -> QValidator:
        return _ShownValidator(self)

    def _in_range(self, v: Num) -> bool:
        return self._accepts(v)

    def _invalid_input_text_error(self, value_text: str) -> str:
        lo, hi, lo_inclusive, hi_inclusive = self._message_limits
        if lo is None and hi is None:
            return f"{value_text} is invalid."
        lo_text = "-inf" if lo is None else pretty_sci_text(lo, sig_digits=3)
        hi_text = "+inf" if hi is None else pretty_sci_text(hi, sig_digits=3)
        return (f"{value_text} must be in {'[' if lo_inclusive else '('}{lo_text}, "
                f"{hi_text}{']' if hi_inclusive else ')'}")

    def _on_editing_finished(self) -> None:
        if self.text().strip() == self._shown_text:      # nothing typed: the value stays exactly as it is
            self._set_invalid_property(False)
            return
        super()._on_editing_finished()
        self._shown_text = self._value_to_text(self._last_value)

    def set_value(self, value: Num) -> None:
        """Show a number; the parameter widget has checked the value itself."""
        self.show_value(value)


class ParameterLineEdit(ParameterWidgetBase[Num]):
    """Parameter widget that exposes a numeric value through a line edit.

    Shown as ``name = [value] (unit)``. Optionally the unit is a combo box
    (``unit_choices``): the number is shown in the chosen unit. Optionally the
    name is a combo box too (``label_choices``): the user chooses which
    quantity the field holds, e.g. wavelength or frequency.

    With choices, the value (``get_value``, ``set_value``, ``valueChanged``)
    is the **number as shown**: in the chosen unit, for the chosen name, so an
    app stores what the user typed (6.7, with the unit "GHz" and the name
    "frequency" from ``get_unit`` and ``get_label_choice``) and gets exactly
    that back. ``get_base_value`` converts it to the base quantity in the base
    unit when the app computes; the limits are those of the base value.

    Choosing another unit or name keeps the quantity and converts the number
    (in full precision, shown rounded to the format). Choosing the old one
    again gives back exactly the number that was there: the widget keeps the
    number last typed or set, with its unit and name, and derives every other
    view from it.

    Signals:
        unitChanged (object): The user chose another unit; sends its key.
            Also emitted when choosing another name brings another unit.
        labelChoiceChanged (object): The user chose another name; sends its key.

    After a choice by the user the widget emits ``labelChoiceChanged`` (for a
    name), then ``unitChanged`` (if the unit changed), then ``valueChanged``
    with the converted number, always and last. The widget is in its new
    state before the first of them, so ``get_value``, ``get_unit`` and
    ``get_label_choice`` agree inside every handler.
    """

    unitChanged = Signal(object)
    labelChoiceChanged = Signal(object)

    def __init__(
            self,
            label: str = "",
            init_val: Num = 0.0,
            val_fmt: str = "{:0.6g}",
            value_is_int: bool = False,
            unit: str = "",
            min_limit: Num | None = None,
            max_limit: Num | None = None,
            min_limit_inclusive: bool = True,
            max_limit_inclusive: bool = True,
            max_length: Optional[int] = None,
            width_chars: Optional[int] = None,
            parent: Optional[QWidget] = None,
            unit_label: Optional[str] = None,
            unit_choices: Optional[Sequence[Any]] = None,
            label_choices: Optional[Sequence[Any]] = None,
            init_unit: Optional[str] = None,
            init_label_choice: Optional[str] = None,
    ) -> None:
        """Initialize the parameter line edit.

        Args:
            label: Parameter name displayed to the left of the line edit
                (not with ``label_choices``).
            init_val: Initial value; with choices, the number in the unit
                and for the name chosen at first (``init_unit``,
                ``init_label_choice``).
            val_fmt: Display format string.
            value_is_int: Whether the value is an integer.
            unit: Optional unit shown to the right in parentheses, as LaTeX
                (the same name as on the sliders).
            min_limit: Optional lower hard limit; with choices, of the base
                quantity in the base unit.
            max_limit: Optional upper hard limit (as ``min_limit``).
            min_limit_inclusive: Whether the lower hard limit is inclusive.
            max_limit_inclusive: Whether the upper hard limit is inclusive.
            max_length: Optional maximum number of characters.
            width_chars: Optional width of the line edit in characters.
            parent: Optional parent widget.
            unit_label: Older name of ``unit``, still accepted.
            unit_choices: Units the user can choose from, shown as a combo
                box right of the field (without parentheses), the value
                being the number in the chosen unit: a sequence of
                ``(latex, scale)`` or ``(latex, scale, key)``, or of mappings
                with ``"label"``, ``"scale"`` and optionally ``"key"``.
                ``scale`` is the size of the unit in the base unit (base m:
                ``("\\mathrm{mm}", 1e-3)``): the base value is the number
                times it. The key (a string, by default the LaTeX
                text) names the unit in ``get_unit`` and ``set_unit``.
            label_choices: Names the user can choose from, shown as a combo
                box in place of the name: a sequence of ``(key, latex)`` or of
                mappings with ``"key"``, ``"label"`` and optionally

                * ``"unit_choices"``: the units of this quantity (otherwise
                  the widget's ``unit_choices``), or ``"unit"``: its fixed
                  unit (otherwise the widget's ``unit``);
                * ``"to_base"`` and ``"from_base"``: functions converting a
                  value of this quantity (in its own base unit) to the base
                  quantity and back, monotonic over the allowed range; or
                * ``"reciprocal": k`` for the common pair ``k / value``
                  (ν = c/λ with ``k = c``; A = 1/τ with ``k = 1``), which can
                  be written in JSON.

                Without a conversion the choice is another name for the same
                number.
            init_unit: Key of the unit selected at first (default: the first).
            init_label_choice: Key of the name selected at first (default:
                the first). ``init_unit`` then belongs to this name.

        Raises:
            TypeError: If both ``unit`` and ``unit_label`` are given, both
                ``label`` and ``label_choices``, choices on an integer line
                edit, or a malformed choice.
            ValueError: If a scale is not positive, a key is used twice or
                unknown, or ``init_val`` is outside the limits.
        """

        super().__init__(parent)
        if unit_label is not None:
            if unit:
                raise TypeError("give either unit or unit_label (its older name), not both")
            unit = unit_label

        self._value_is_int = value_is_int
        self._parse = int if value_is_int else float
        self._converting = unit_choices is not None or label_choices is not None
        self._unit_label: MathLabel | None = None
        self._unit_combo: MathComboBox | None = None
        self._name_combo: MathComboBox | None = None
        self._eq_label: MathLabel | None = None

        if self._converting:
            if value_is_int:
                raise TypeError("an integer line edit (value_is_int) takes no unit_choices or label_choices: "
                                "a converted value is not an integer")
            if label_choices is not None and label:
                raise TypeError("give either label or label_choices, not both")
            if init_unit is not None and not isinstance(init_unit, str):
                raise TypeError(f"init_unit must be a unit key (a string), got {init_unit!r}")
            self._min_limit = None if min_limit is None else float(min_limit)
            self._max_limit = None if max_limit is None else float(max_limit)
            if self._min_limit is not None and self._max_limit is not None and self._min_limit > self._max_limit:
                raise ValueError("min_limit must be <= max_limit")
            self._min_limit_inclusive = bool(min_limit_inclusive)
            self._max_limit_inclusive = bool(max_limit_inclusive)
            self._shared_units = None if unit_choices is None else _parse_units(unit_choices, "unit_choices")
            self._fixed_unit = unit
            self._choices = self._parse_label_choices(label_choices, label)
            self._choice_index = 0
            self._unit_memory: Dict[Any, str] = {}      # last unit of the shared list (None) or of a name (its key)
            if init_label_choice is not None:
                self._choice_index = self._index_of_choice(init_label_choice)
            if init_unit is not None:
                self._remember_unit(self._choice, init_unit)
            # The number last typed or set, where it was (name key, unit key), and its base value.
            # Every other view is converted from this one, so the way back is exact.
            self._anchor_key: Optional[Tuple[Any, Optional[str]]] = None
            self._anchor_number = 0.0
            self._anchor_base = 0.0
            self._set_number(float(self._validate_value(init_val)))
            self._build_converting(val_fmt, max_length, width_chars)
            self._make_layout()
            self._sync_unit_widgets()
            self._refresh_shown()
            return

        if init_unit is not None or init_label_choice is not None:
            raise TypeError("init_unit and init_label_choice need unit_choices or label_choices")
        self._label = MathLabel(f"{label}=", alignment=Qt.AlignRight | Qt.AlignVCenter)
        self._measured_name_width = self._label.sizeHint().width()
        if unit:
            self._unit_label = MathLabel(f"({unit})")
        self._line_edit = NumericLineEdit(
            init_val=init_val,
            value_is_int=value_is_int,
            val_fmt=val_fmt,
            min_limit=min_limit,
            max_limit=max_limit,
            min_limit_inclusive=min_limit_inclusive,
            max_limit_inclusive=max_limit_inclusive,
            place_holder_text="Enter an int" if value_is_int else "Enter a float",
            max_length=max_length,
            width_chars=width_chars,
        )
        self._line_edit.valueChanged.connect(self._on_values_changed)

        self._make_layout()

    # ----- construction with choices -----
    def _parse_label_choices(self, label_choices: Optional[Sequence[Any]], label: str) -> List[_Choice]:
        """Return the name choices; without ``label_choices``, the one fixed name."""
        if label_choices is None:
            return [_Choice(None, label, self._shared_units, False, self._fixed_unit, None, None)]
        if isinstance(label_choices, (str, bytes, Mapping)) or not isinstance(label_choices, Sequence):
            raise TypeError("label_choices must be a sequence of choices")
        choices: List[_Choice] = []
        for item in label_choices:
            if isinstance(item, Mapping):
                spec = dict(item)
            elif isinstance(item, Sequence) and not isinstance(item, (str, bytes)) and len(item) == 2:
                spec = {"key": item[0], "label": item[1]}
            else:
                raise TypeError(f"label_choices: a choice is (key, latex) or a mapping, got {item!r}")
            unknown = set(spec) - {"key", "label", "unit_choices", "unit", "to_base", "from_base", "reciprocal"}
            if unknown:
                raise TypeError(f"label_choices: unknown key(s) {sorted(unknown)} in {spec!r}")
            key, text = spec.get("key"), spec.get("label")
            if not isinstance(key, str) or not key:
                raise TypeError(f"label_choices: a choice needs a 'key' (a non-empty string), got {key!r}")
            if not isinstance(text, str) or not text:
                raise TypeError(f"label_choices: choice {key!r} needs a 'label' (LaTeX), got {text!r}")
            if any(c.key == key for c in choices):
                raise ValueError(f"label_choices: key {key!r} is used twice")

            to_base, from_base = spec.get("to_base"), spec.get("from_base")
            if "reciprocal" in spec:
                k = spec["reciprocal"]
                if to_base is not None or from_base is not None:
                    raise TypeError(f"label_choices: choice {key!r} has both 'reciprocal' and conversion functions")
                if isinstance(k, bool) or not isinstance(k, numbers.Real) or k == 0 or not math.isfinite(k):
                    raise ValueError(f"label_choices: 'reciprocal' of {key!r} must be a non-zero number, got {k!r}")
                to_base = from_base = _reciprocal(float(k))
            if (to_base is None) != (from_base is None):
                raise TypeError(f"label_choices: choice {key!r} needs both 'to_base' and 'from_base'")
            if to_base is not None and not (callable(to_base) and callable(from_base)):
                raise TypeError(f"label_choices: 'to_base' and 'from_base' of {key!r} must be functions")

            own = spec.get("unit_choices")
            if own is not None:
                units: Optional[List[_Unit]] = _parse_units(own, f"label_choices[{key!r}]: unit_choices") or None
                fixed = spec.get("unit", "")
            elif "unit" in spec:
                units, fixed = None, spec["unit"]
            else:
                units, fixed = self._shared_units, self._fixed_unit
            own_units = own is not None or "unit" in spec
            choices.append(_Choice(key, text, units, own_units, fixed or "", to_base, from_base))
        if not choices:
            raise ValueError("label_choices must not be empty")
        return choices

    def _build_converting(self, val_fmt: str, max_length: Optional[int], width_chars: Optional[int]) -> None:
        """Create the child widgets of a line edit with choices, in tab order."""
        if len(self._choices) > 1 or self._choices[0].key is not None:
            self._name_combo = MathComboBox([(c.label, c.key) for c in self._choices], parent=self)
            self._name_combo.set_current_key(self._choice.key)
            self._name_combo.currentKeyChanged.connect(self._on_label_picked)
            self._eq_label = MathLabel("=", parent=self)
            self._label = None
            self._measured_name_width = self._name_combo.sizeHint().width() + self._eq_label.sizeHint().width()
        else:
            self._label = MathLabel(f"{self._choice.label}=", alignment=Qt.AlignRight | Qt.AlignVCenter)
            self._measured_name_width = self._label.sizeHint().width()

        self._line_edit = _ShownNumberEdit(
            accepts=self._accepts_shown,
            non_negative=self._never_negative(),
            val_fmt=val_fmt,
            place_holder_text="Enter a float",
            max_length=max_length,
            width_chars=width_chars,
        )
        self._line_edit.valueChanged.connect(self._on_shown_edited)

        self._unit_label = MathLabel("", parent=self)
        self._unit_combo = MathComboBox(parent=self)
        self._unit_combo.currentKeyChanged.connect(self._on_unit_picked)

    def _make_layout(self) -> None:
        """Create the layout used by this widget."""

        gl = QGridLayout(self)
        gl.setSpacing(0)
        self._gl = gl
        if self._converting:
            # name (label with "=", or combo box) | "=" | field | unit label | gap | unit combo box | free
            if self._name_combo is not None:
                gl.addWidget(self._name_combo, 0, 0, Qt.AlignRight | Qt.AlignVCenter)
                gl.addWidget(self._eq_label, 0, 1)
            else:
                gl.addWidget(self._label, 0, 0)
            gl.addWidget(self._line_edit, 0, 2)
            gl.addWidget(self._unit_label, 0, 3)
            gl.addWidget(self._unit_combo, 0, 5)
            gl.setColumnStretch(6, 1)
            if self._name_combo is not None:
                QWidget.setTabOrder(self._name_combo, self._line_edit)
            QWidget.setTabOrder(self._line_edit, self._unit_combo)
            self._update_layout()
            return
        gl.addWidget(self._label, 0, 0)
        gl.addWidget(self._line_edit, 0, 1)
        if self._unit_label is not None:
            gl.addWidget(self._unit_label, 0, 2)
            gl.setColumnStretch(3, 1)
        else:
            gl.setColumnStretch(2, 1)
        self._update_layout()

    def _update_layout(self) -> None:
        """Reserve the effective name width for the label column.

        With a name combo box the "=" has a column of its own right before
        the field; the combo box sits at the right of what is left, so the
        "=" follows it directly and the fields of a panel column line up.
        """

        width = self._effective_name_width()
        if self._eq_label is not None:
            width -= self._eq_label.sizeHint().width()
        self._gl.setColumnMinimumWidth(0, max(0, width))

    # ----- internal helpers -----
    def set_label(self, label: str) -> None:
        """Change the parameter name shown to the left (e.g. n(r) → n(x)).

        The panel re-aligns its column when the name gets wider or narrower.

        Args:
            label: New name, rendered as math like the one given at construction.

        Raises:
            TypeError: If the name is a combo box (``label_choices``).
        """
        if self._label is None:
            raise TypeError("this line edit has label_choices; its name is chosen, not set")
        if self._converting:
            self._choices[0].label = label
        self._label.set_text(f"{label}=")
        self._measured_name_width = self._label.sizeHint().width()
        self._update_layout()
        self.nameWidthChanged.emit(self._measured_name_width)

    def _on_values_changed(self) -> None:
        """Handle the values changed event."""

        self.valueChanged.emit(self.get_value())

    # ----- choices: state -----
    @property
    def _choice(self) -> _Choice:
        """The name choice currently shown."""
        return self._choices[self._choice_index]

    def _index_of_choice(self, key: Any) -> int:
        for i, c in enumerate(self._choices):
            if c.key is not None and c.key == key:
                return i
        raise ValueError(f"no label choice with key {key!r}; keys: {[c.key for c in self._choices if c.key]}")

    @staticmethod
    def _memory_slot(choice: _Choice) -> Any:
        """Units given for one name are remembered for it; the widget's list is shared."""
        return choice.key if choice.own_units else None

    def _remember_unit(self, choice: _Choice, key: str) -> None:
        if not choice.units or all(u.key != key for u in choice.units):
            keys = [u.key for u in choice.units or []]
            raise ValueError(f"no unit with key {key!r}; keys: {keys}")
        self._unit_memory[self._memory_slot(choice)] = key

    def _unit_of(self, choice: _Choice) -> Optional[_Unit]:
        """Return the unit a name is shown in: the one last used for it, else its first."""
        if not choice.units:
            return None
        key = self._unit_memory.get(self._memory_slot(choice))
        return next((u for u in choice.units if u.key == key), choice.units[0])

    def _require_choices(self, what: str) -> None:
        if not self._converting:
            raise TypeError(f"{what} needs a line edit built with unit_choices or label_choices")

    # ----- choices: conversion -----
    def _key(self) -> Tuple[Any, Optional[str]]:
        """Return the current name and unit, as keys."""
        unit = self._unit_of(self._choice)
        return (self._choice.key, None if unit is None else unit.key)

    def _set_number(self, number: float) -> None:
        """Take a number, in the current name and unit, as the value from now on."""
        self._anchor_key = self._key()
        self._anchor_number = number
        self._anchor_base = self._base_of(number, finite=False)

    def _number(self) -> float:
        """Return the value: the number in the current name and unit.

        Where it was typed or set, exactly that number; elsewhere converted
        from its base value, rounded only against float noise.
        """
        if self._anchor_key == self._key():
            return self._anchor_number
        return _tidy(self._to_shown(self._anchor_base))

    def _to_shown(self, base: float) -> float:
        """Return the number shown for a base value (nan where the conversion fails)."""
        choice, unit = self._choice, self._unit_of(self._choice)
        try:
            value = float(choice.from_base(base)) if choice.from_base is not None else base
            return value / unit.scale if unit is not None else value
        except (ArithmeticError, ValueError):
            return math.nan

    def _base_of(self, number: float, finite: bool = True) -> Optional[float]:
        """Return the base value of a number in the current name and unit, or ``None`` where it has none.

        A result within rounding of a limit is that limit: the limits are
        given in the base unit, the number in another. With ``finite`` (typed
        numbers) an infinite result counts as none.
        """
        choice, unit = self._choice, self._unit_of(self._choice)
        try:
            value = number * unit.scale if unit is not None else number
            base = float(choice.to_base(value)) if choice.to_base is not None else float(value)
        except (ArithmeticError, ValueError):
            return None
        if not math.isfinite(base):
            return None if finite else base
        for limit in (self._min_limit, self._max_limit):
            if limit is not None and math.isclose(base, limit, rel_tol=_LIMIT_REL_TOL, abs_tol=0.0):
                return limit
        return base

    def _base_in_range(self, base: float) -> bool:
        """Check a base value against the limits (nan passes, as in the plain line edit)."""
        lo, hi = self._min_limit, self._max_limit
        if lo is not None and (base < lo or (base == lo and not self._min_limit_inclusive)):
            return False
        if hi is not None and (base > hi or (base == hi and not self._max_limit_inclusive)):
            return False
        return True

    def _accepts_shown(self, shown: float) -> bool:
        """Return whether a typed number, in the shown unit, is an allowed value."""
        base = self._base_of(shown)
        return base is not None and self._base_in_range(base)

    def _never_negative(self) -> bool:
        """Return whether no choice can show a negative number (the field needs no room for "-")."""
        lo = self._min_limit
        if lo is None or lo < 0:
            return False
        sample = lo + 1.0 if self._max_limit is None else (lo + self._max_limit) / 2.0
        for choice in self._choices:
            if choice.from_base is None:
                continue
            try:
                if not float(choice.from_base(sample)) >= 0:
                    return False
            except (ArithmeticError, ValueError):
                return False
        return True

    def _shown_limits(self) -> Tuple[Optional[float], Optional[float], bool, bool]:
        """Return the limits in the shown quantity and unit, for the invalid-input warning.

        A decreasing conversion (ν = c/λ) swaps them; a limit that has no
        finite image is left out.
        """
        ends = []
        for limit, inclusive, open_end in ((self._min_limit, self._min_limit_inclusive, -math.inf),
                                           (self._max_limit, self._max_limit_inclusive, math.inf)):
            shown = self._to_shown(open_end if limit is None else limit)
            ends.append((shown, inclusive and limit is not None))
        (a, a_inc), (b, b_inc) = ends
        if a > b:
            (a, a_inc), (b, b_inc) = (b, b_inc), (a, a_inc)
        lo = a if math.isfinite(a) else None
        hi = b if math.isfinite(b) else None
        return lo, hi, a_inc or lo is None, b_inc or hi is None

    def _refresh_shown(self) -> None:
        """Show the value in the current name and unit."""
        self._line_edit.set_message_limits(*self._shown_limits())
        self._line_edit.show_value(self._number())

    def _sync_unit_widgets(self) -> None:
        """Show the unit combo box or the fixed unit of the current name."""
        choice = self._choice
        # room for the widest unit list of any name: the row keeps its width when the name changes
        self._unit_combo.setMinimumWidth(max(
            (self._unit_combo.width_for_items([u.label for u in c.units]) for c in self._choices if c.units),
            default=0))
        if choice.units:
            self._unit_combo.set_items([(u.label, u.key) for u in choice.units])
            self._unit_combo.set_current_key(self._unit_of(choice).key)
        elif choice.unit:
            self._unit_label.set_text(f"({choice.unit})")
        self._unit_combo.setVisible(bool(choice.units))
        self._unit_label.setVisible(not choice.units and bool(choice.unit))
        self._gl.setColumnMinimumWidth(4, _UNIT_GAP if choice.units else 0)

    def _commit_pending_text(self) -> None:
        """Take over a number typed but not yet committed, before the shown unit changes.

        (A wheel turn over a combo box changes it without taking the focus
        from the field.) Invalid text is dropped.
        """
        edit = self._line_edit
        if edit.text().strip() != edit.shown_text() and edit._can_commit():
            edit._on_editing_finished()

    def _on_shown_edited(self, shown: float) -> None:
        """The user committed a number: it is the value now, as typed."""
        if self._base_of(shown) is None:
            return
        self._set_number(float(shown))
        self.valueChanged.emit(self._anchor_number)

    def _on_unit_picked(self, key: str) -> None:
        """The user chose another unit: same quantity, another number."""
        self._commit_pending_text()
        self._remember_unit(self._choice, key)
        self._refresh_shown()
        self.unitChanged.emit(key)
        self.valueChanged.emit(self._number())

    def _on_label_picked(self, key: str) -> None:
        """The user chose another name: same quantity, shown as another one."""
        self._commit_pending_text()
        unit_before = self.get_unit()
        self._choice_index = self._index_of_choice(key)
        self._sync_unit_widgets()
        self._refresh_shown()
        self.labelChoiceChanged.emit(key)
        if self.get_unit() != unit_before:
            self.unitChanged.emit(self.get_unit())
        self.valueChanged.emit(self._number())

    # ----- public API -----
    def get_value(self) -> Num:
        """Return the current value (with choices: the number in the chosen unit, for the chosen name)."""

        if self._converting:
            return self._number()
        return self._line_edit.get_value()

    def get_base_value(self) -> Num:
        """Return the value as the base quantity in the base unit.

        With choices, the number times its unit, through the conversion of
        the chosen name; it does not change when the user chooses another
        unit or name. Without choices, the value itself.
        """
        if self._converting:
            return self._anchor_base
        return self._line_edit.get_value()

    def set_base_value(self, value: Num) -> None:
        """Set the value by its base quantity in the base unit, without emitting signals.

        The field shows it converted to the chosen name and unit. Without
        choices this is ``set_value``.

        Raises:
            TypeError: If ``value`` is not a number.
            ValueError: If it is outside the limits.
        """
        if not self._converting:
            self.set_value(value)
            return
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            raise TypeError(f"value must be a number, not {type(value).__name__}")
        if not self._base_in_range(float(value)):
            raise ValueError(self._range_error())
        self._anchor_key = None
        self._anchor_base = float(value)
        self._refresh_shown()

    def get_unit(self) -> Optional[str]:
        """Return the key of the chosen unit, or ``None`` when the unit is not a choice."""
        if not self._converting:
            return None
        unit = self._unit_of(self._choice)
        return None if unit is None else unit.key

    def set_unit(self, key: str) -> None:
        """Choose the unit, without emitting signals.

        As when the user picks it: the quantity (``get_base_value``) stays
        the same and the number (``get_value``) is converted to the new unit.
        To set a number together with its unit, set the unit first, then the
        value.

        Args:
            key: Key of one of the units of the current name.

        Raises:
            TypeError: If the line edit has no choices.
            ValueError: If the current name has no unit with this key.
        """
        self._require_choices("set_unit")
        self._remember_unit(self._choice, key)
        self._unit_combo.set_current_key(key)
        self._refresh_shown()

    def get_label_choice(self) -> Optional[str]:
        """Return the key of the chosen name, or ``None`` when the name is not a choice."""
        return self._choice.key if self._converting else None

    def set_label_choice(self, key: str) -> None:
        """Choose the name (the quantity the field shows), without emitting signals.

        As when the user picks it: the base value stays the same and the
        number (``get_value``) is converted to the new quantity. The unit
        becomes the one last used for this name (its first unit when none
        was chosen yet). To set a number together with its name and unit,
        set the name, then the unit, then the value.

        Raises:
            TypeError: If the line edit has no ``label_choices``.
            ValueError: If no name has this key.
        """
        if not self._converting or self._name_combo is None:
            raise TypeError("set_label_choice needs a line edit built with label_choices")
        self._choice_index = self._index_of_choice(key)
        self._name_combo.set_current_key(key)
        self._sync_unit_widgets()
        self._refresh_shown()

    def unit_keys(self) -> List[str]:
        """Return the keys of the units of the current name (empty without unit choices)."""
        if not self._converting:
            return []
        return [u.key for u in self._choice.units or []]

    def label_choice_keys(self) -> List[str]:
        """Return the keys of the name choices (empty without ``label_choices``)."""
        if not self._converting or self._name_combo is None:
            return []
        return [c.key for c in self._choices]

    def set_unit_choices(self, unit_choices: Sequence[Any], current: Optional[str] = None,
                         label_choice: Optional[str] = None) -> None:
        """Replace the units the user can choose from, without emitting signals.

        The base value stays the same; the number is converted if its unit
        is gone or has another scale. The chosen unit is kept when its key
        is still there; otherwise ``current`` is chosen, or the first unit.

        Args:
            unit_choices: New units, as for the constructor (not empty).
            current: Key to choose when the old one is gone.
            label_choice: Key of the name whose own units are replaced;
                ``None`` replaces the widget's ``unit_choices``, which every
                name without units of its own uses.

        Raises:
            TypeError: If the line edit has no choices.
            ValueError: If ``unit_choices`` is empty or ``label_choice`` unknown.
        """
        self._require_choices("set_unit_choices")
        units = _parse_units(unit_choices, "unit_choices")
        if not units:
            raise ValueError("unit_choices must not be empty")
        anchor_scale = self._anchor_scale()
        if label_choice is None:
            targets = [c for c in self._choices if not c.own_units]
            self._shared_units = units
            slot = None
        else:
            target = self._choices[self._index_of_choice(label_choice)]
            target.own_units = True
            targets, slot = [target], target.key
        for choice in targets:
            choice.units = units
        if self._unit_memory.get(slot) not in [u.key for u in units]:
            self._unit_memory.pop(slot, None)
            if current is not None and any(u.key == current for u in units):
                self._unit_memory[slot] = current
        if self._anchor_scale() != anchor_scale:
            self._anchor_key = None              # the number's unit is gone: only the quantity is left
        self._sync_unit_widgets()
        self._refresh_shown()

    def _anchor_scale(self) -> Optional[float]:
        """Return the scale of the unit the kept number is in (``None`` without one)."""
        if self._anchor_key is None:
            return None
        name, unit_key = self._anchor_key
        choice = next((c for c in self._choices if c.key == name), None)
        return next((u.scale for u in (choice.units or []) if u.key == unit_key), None) if choice else None

    def _range_error(self) -> str:
        """Return the message for a value outside the limits."""
        lo = "-inf" if self._min_limit is None else pretty_sci_text(self._min_limit, sig_digits=3)
        hi = "+inf" if self._max_limit is None else pretty_sci_text(self._max_limit, sig_digits=3)
        return (f"New value must be in {'[' if self._min_limit_inclusive else '('}{lo}, "
                f"{hi}{']' if self._max_limit_inclusive else ')'} as the base quantity in the base unit")

    def _validate_value(self, value: Num) -> Num:
        """Validate a value before applying it.

        Args:
            value: Proposed value.

        Returns:
            Validated value.

        Raises:
            TypeError: If ``value`` is not a number, or not an integer on an
                integer line edit. ``bool`` is rejected.
            ValueError: With choices, if the value has no base value or
                that is outside the limits (without choices, the line edit
                raises it when the value is applied).
        """
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            raise TypeError(f"value must be a number, not {type(value).__name__}")
        if self._value_is_int and not isinstance(value, numbers.Integral):
            raise TypeError(f"value must be an int, not {type(value).__name__}")
        if self._converting:
            base = self._base_of(float(value), finite=False)
            if base is None or not self._base_in_range(base):
                raise ValueError(self._range_error())
        return value

    def _apply_value(self, value: Num) -> None:
        """Apply a validated value to the widget state."""

        if self._converting:
            self._set_number(float(value))
            self._refresh_shown()
            return
        self._line_edit.set_value(self._parse(value))
