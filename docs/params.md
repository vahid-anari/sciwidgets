# Parameter widgets

Small input widgets for single parameters: a number field, a choice and an
on/off switch, plus two editors for pulse and step profiles. They share one interface with the [sliders](sliders.md), so a
panel can treat every parameter the same way. Import them from
`sciwidgets.params`.

| Widget | Value | Use it for |
|--------|-------|------------|
| `ParameterLineEdit` | `int` or `float` | a number typed by the user, with a LaTeX name and unit |
| `ParameterComboBox` | `str` | one choice from a fixed list |
| `ParameterToggle` | `bool` | an option that is on or off, optionally with a formula for each state |
| `NumericLineEdit` | `int` or `float` | the bare validated number field, without name or unit |
| `PulseProfileWidget` | `dict` | a time profile made of N sech² pulses ([profile editors](#profile-editors)) |
| `StepProfileWidget` | `float` or `dict` | a constant, or smoothed steps between N levels |

<img src="figures/params_demo.png" width="630" alt="Parameter widgets demo, with invalid input marked in red">

Run `python -m sciwidgets.params` to try them.

## ParameterLineEdit

```python
from sciwidgets.params import ParameterLineEdit

t0 = ParameterLineEdit(
    label="t_0", unit=r"\mathrm{s}",
    init_val=5.0, val_fmt="{:.1f}",
    min_limit=0.0, min_limit_inclusive=False,   # t0 > 0
)
n = ParameterLineEdit(label="N", init_val=10, value_is_int=True)
```

| Argument | Default | Meaning |
|----------|---------|---------|
| `label` | required | Name in LaTeX math mode, shown as `label =` |
| `init_val` | required | Initial value |
| `val_fmt` | `"{:0.6g}"` | Display format; typed values are rounded to it |
| `value_is_int` | `False` | Accept integers only |
| `unit` | `""` | Unit in LaTeX, shown in parentheses (older name: `unit_label`, still accepted) |
| `min_limit`, `max_limit` | `None` | Allowed bounds |
| `min_limit_inclusive`, `max_limit_inclusive` | `True` | Whether the bound itself is allowed |
| `max_length` | `None` | Maximum number of characters |
| `width_chars` | `None` | Fixed field width, in digits; by default the field is never narrower than the longest text its format produces (e.g. `-8.88889e+300`) |

## NumericLineEdit

The number field inside `ParameterLineEdit`, usable on its own wherever you
need validated numeric input:

```python
from sciwidgets.params import NumericLineEdit

edit = NumericLineEdit(init_val=1.5, min_limit=0.0, max_limit=100.0, val_fmt="{:.3g}")
edit.valueChanged.connect(lambda v: print("new value:", v))
```

How it behaves:

- While typing, anything that could still become a valid number is accepted,
  and out-of-range or incomplete input gets a **red frame**. Text that can
  never be a number (letters, say) is refused outright. Scientific notation
  such as `1.5e-3` works; `inf` and `nan` do not.
- The value is **committed** on Enter, Tab, or when focus moves elsewhere;
  only then is `valueChanged` emitted, and only if the value really changed.
- Leaving the field with invalid text shows a warning explaining the allowed
  range, restores the last valid value and returns focus to the field.

The red frame is drawn by `SciStyle`, so call `apply_sci_style(app)` at
startup (see [style](style.md)).

Other methods: `get_value()`, `set_value(v)`, `set_fmt(fmt)`,
`set_width_chars(n)` (`None` goes back to fitting the format), `text_fit_width()`.

## ParameterComboBox

```python
from sciwidgets.params import ParameterComboBox

unit = ParameterComboBox(label="t", items=["d", "h", "m", "s", "ms"])
unit.set_value("ms")
```

The value is the selected text. `set_value` raises `ValueError` for text that
is not one of the items. `set_items(items, current=None)` replaces the list
silently: the current text is kept when it is still there, otherwise
`current` or the first item is selected; `items()` returns the list.

With `label=""` the combo box has no name: no lone "=" and no room kept for a
name, so it starts at the left edge of its column (for a choice whose items
name it, such as "Wavelength" / "Frequency" before the matching field).

## ParameterToggle

A checkbox with an optional formula after its text that changes with the state.
The checkbox starts at the left edge of its column (a toggle has no name column,
so it is not indented to line up with the slider names):

```python
from sciwidgets.params import ParameterToggle

normalize = ParameterToggle(
    text="Normalize to max",
    label_on=r"F = I / \max(I) \times I_\mathrm{scale}",
    label_off=r"F = I \times I_\mathrm{scale}",
    checked=True,
)
```

Leave `label_on` / `label_off` as `None` to show nothing in that state, or
both to get a plain checkbox.

`math_text` shows math right after the (plain) text, e.g.
`ParameterToggle(text="Time unit", math_text=r"T = \tau_R")`; a click on it
toggles the box like a click on the text. `set_text(text, math_text=None)`
changes both at run time (the toggle keeps its value).

## Profile editors

Two larger editors describe a function of one variable (usually time) by a few
numbers per component, with the formula shown next to the sliders. Both have
one array slider per quantity (an index selects which component the sliders
show), an N spin box, a Symmetric switch, "Use same" switches that give all
components one value, an optional regular spacing of the centres, and a
Show values button that lists every component.

**`PulseProfileWidget`**: a sum of N sech² pulses,

    f(x) = Σᵢ aⁱ sech²((x − x0ⁱ) / wⁱ),     i = 0 … N−1

**`StepProfileWidget`**: a constant (N = 1) or smoothed steps between N levels,

    f(x) = y⁰ + Σᵢ (yⁱ − yⁱ⁻¹)/2 · (1 + tanh((x − x0ⁱ) / wⁱ)),     i = 1 … N−1

In asymmetric mode `wⁱ` is `wlⁱ` left of `x0ⁱ` and `wrⁱ` right of it. With the
spacing on, the centres are `x0ⁱ = x0⁰ + i·xp` (pulses) or
`x0ⁱ = x0¹ + (i−1)·xp` (steps), and only the first centre can be moved. The
step arrays `x0`, `w`, `wl`, `wr` have N values like `y`; index 0 has no step
and is not used. A constant level may be +inf (from the slider's menu).

```python
from sciwidgets.params import PulseProfileWidget

width = {"min_val": 0.0, "max_val": 20.0, "init_vals": [10.0], "min_limit": 0.0, "unit": "T_0"}
pump = PulseProfileWidget({
    "f": r"\Lambda_n", "x": r"\tau",
    "a":  {"label": r"\Lambda", "html_label": "Λ", "min_val": 0.0, "max_val": 1.0, "init_vals": [0.5]},
    "x0": {"label": r"\tau_0", "html_label": "τ<sub>0</sub>", "unit": "T_0",
           "min_val": 0.0, "max_val": 300.0, "init_vals": [65.0]},
    "w":  {"label": "w", "html_label": "w", **width},
    "wl": {"label": "w_l", "html_label": "w<sub>l</sub>", **width},
    "wr": {"label": "w_r", "html_label": "w<sub>r</sub>", **width},
    "xp": {"label": r"\tau_p", "unit": "T_0", "min_val": 0.0, "max_val": 300.0, "init_val": 250.0},
    "same_a": {"label": "Use Same Λ"}, "same_w": {"label": "Use Same w"},
    "same_wl": {"label": "Use Same wₗ"}, "same_wr": {"label": "Use Same wᵣ"},
    "use_xp": {"label": "Use τₚ"},
})
```

The description can also be given as keyword arguments, which is how a
[panel](panel.md) passes it: use `{"type": "pulse", ...}` or
`{"type": "step", ...}` there; both types are registered. Its keys:

| Key | Meaning |
|-----|---------|
| `f`, `x` | names of the function and its variable in the formula (LaTeX; default `f`, `x`) |
| `show_formula` | `False` leaves out the formula box, for an app that shows the formula itself (default `True`); the Symmetric box's tooltip then explains the left and right widths |
| `a` (pulse) / `y` (step), `x0`, `w`, `wl`, `wr` | `MultiVariableSlider` properties: `label`, `html_label` (Show values table), `unit`, `min_val`, `max_val`, `init_vals`, `val_fmt` (default `"{:.3S}"`), `min_limit`, `max_limit`, `min_limit_inclusive`, `max_limit_inclusive`, `show_range` |
| `xp` | `FloatSlider` properties of the spacing (`init_val`) |
| `symmetric`, `arr_length`, `current_idx` | start in symmetric mode (default true), N (default 1), selected index |
| `same_a` (pulse only), `same_w`, `same_wl`, `same_wr`, `use_xp` | check boxes: `{"label": ..., "checked": ...}` |

Units are whatever the description gives: nothing is assumed.

The **value** of a pulse editor is a dict with the arrays `a`, `x0`, `w`, `wl`,
`wr`, the spacing `xp`, `arr_length`, `current_idx`, and the options
`symmetric`, `same_a`, `same_w`, `same_wl`, `same_wr`, `use_xp`. A step editor
returns the level as a `float` when N = 1, otherwise the same dict with `y`
instead of `a` and no `same_a`. `set_value` takes a partial dict (missing keys
keep their values); a step editor also takes a number (N = 1), and when `y` is
given, N follows its length and the other arrays are trimmed or padded. The
**config** is `{key: slider config}` for the six sliders.

`get_current_span()` returns `(x0, wl/2, wr/2)` of the selected pulse or step,
for highlighting it in a plot.

To compute the profile a value describes, use the numpy evaluators:

```python
import numpy as np
from sciwidgets.params import evaluate_pulse, evaluate_step

tau = np.linspace(0.0, 300.0, 3001)
lam = evaluate_pulse(pump.get_value(), tau)   # None or {} gives zeros
t1 = evaluate_step(45.0, tau)                 # a constant
```

A zero width gives a pulse only at its centre and a sharp step (half-way at
the centre); an infinite width gives a constant pulse and half a step.

Run `python -m sciwidgets.params.profiles` to try both with a plot.

## The shared interface

All parameter widgets and sliders derive from `ParameterWidgetBase` and offer:

| Method / signal | Meaning |
|-----------------|---------|
| `get_value()` / `set_value(v)` | read or set the value |
| `get_config()` / `set_config(cfg)` | read or set the configuration (range, format; empty for the line edit, combo box and toggle) |
| `valueChanged` | the user changed the value |
| `defaultChanged`, `configChanged` | the user changed the default or the configuration (sliders) |
| `get_name_width()` / `set_name_width(w)` | align the name column across a panel |
| `get_value_width()` / `set_value_width(w)` | align the value column across a panel |
| `nameWidthChanged`, `valueWidthChanged` | a measured width changed, so re-align |

Two rules hold for all of them:

- **Signals are for user actions only.** `set_value` and `set_config` never
  emit `valueChanged` or `configChanged`, so restoring saved state does not
  trigger your handlers.
- **`set_config` ignores unknown keys.** A config saved by an older version
  with extra keys still loads; missing keys keep their current values.

See [sliders](sliders.md#aligning-sliders-in-a-panel) for an alignment example
that works for every widget on this page too.

## Writing your own parameter widget

Subclass `ParameterWidgetBase` and implement three methods; `set_value` then
validates before anything changes:

```python
from PySide6.QtWidgets import QSpinBox
from sciwidgets.params import ParameterWidgetBase


class SpinParameter(ParameterWidgetBase[int]):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._spin = QSpinBox(self)
        # emit only for user actions:
        self._spin.valueChanged.connect(lambda v: self.valueChanged.emit(v))

    def get_value(self) -> int:
        return self._spin.value()

    def _validate_value(self, value: int) -> int:
        if not isinstance(value, int):
            raise TypeError("value must be an int")
        return value

    def _apply_value(self, value: int) -> None:
        self._spin.blockSignals(True)   # keep set_value silent
        self._spin.setValue(value)
        self._spin.blockSignals(False)
```
