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
| `unit_choices` | `None` | Units the user chooses from, as a combo box after the field ([below](#choosing-the-unit-and-the-name)) |
| `label_choices` | `None` | Names the user chooses from, as a combo box in place of `label` |
| `init_unit`, `init_label_choice` | `None` | Keys of the unit and the name chosen at first (default: the first ones) |

### Choosing the unit and the name

With `unit_choices` the unit is a combo box, and the number is in the unit
the user picks: 10 mm becomes 1 cm. With `label_choices` the name is a combo
box too, and the user picks which quantity the field holds: wavelength or
frequency, lifetime or Einstein A.

```python
C = 299792458.0
LENGTHS = [(r"\mathrm{m}", 1.0, "m"), (r"\mathrm{mm}", 1e-3, "mm"), ("\\mathrm{µm}", 1e-6, "um")]
FREQUENCIES = [(r"\mathrm{Hz}", 1.0, "Hz"), (r"\mathrm{GHz}", 1e9, "GHz")]

waist = ParameterLineEdit(label="w_0", init_val=540, unit_choices=LENGTHS, init_unit="um")

line = ParameterLineEdit(
    init_val=44.9, init_unit="mm",                                  # 44.9 mm
    min_limit=0.0, min_limit_inclusive=False,                       # wavelength > 0 m
    label_choices=[
        {"key": "wavelength", "label": r"\lambda", "unit_choices": LENGTHS},
        {"key": "frequency", "label": r"\nu", "unit_choices": FREQUENCIES, "reciprocal": C},
    ],
)
line.get_value(), line.get_unit(), line.get_label_choice()    # 44.9, "mm", "wavelength"
line.get_base_value()                                         # 0.0449 (the wavelength in m)
```

**The value is the number as entered**, in the chosen unit and for the chosen
name: `init_val`, `get_value()`, `set_value()` and `valueChanged` are that
number. An app stores the three together (44.9, `"mm"`, `"wavelength"`), its
files read as the user typed them, and a stored number comes back exactly:
44.9, not 44.900000000000006.

**The base value is asked for when the app computes**: `get_base_value()`
converts the number to the base quantity in the base unit (the number times
its unit, through the name's conversion); `set_base_value(x)` sets the value
that way, shown in the chosen unit. The base unit is the one with scale 1 of
the name without a conversion; here the wavelength in m.

When the user picks another unit or name, the quantity stays the same and the
number is converted, in full precision (only float noise is rounded away, at
15 digits: 44.9 mm is 4.49 cm, not 4.4900000000000002) and shown rounded to
`val_fmt` as usual. **Picking the old unit or name again gives back exactly
the number that was there**: 6.7 GHz, a look at the wavelength, and back is
6.7 again. The widget keeps the number last typed or set and converts every
other view from it, until a number is typed or set again. A typed number is
rounded to `val_fmt` first, as everywhere; `set_value` keeps the number in
full.

A **unit** is `(latex, scale)` or `(latex, scale, key)` (or a mapping with
`"label"`, `"scale"`, `"key"`): `scale` is the size of the unit in the base
unit, so the base value is the number times it. The key is a string that
names the unit in `get_unit()` / `set_unit()` and in saved settings; it
defaults to the LaTeX text. A fixed `unit=` stays available (shown in
parentheses; the combo box has none).

Units are set upright with `\mathrm{...}`. For a micro sign write the
character itself, `"\\mathrm{µm}"`: it is upright with LaTeX and with
mathtext (`\mu` is the italic Greek letter in both, also inside `\mathrm`
with LaTeX). This holds for every math label, e.g. `unit="\\mathrm{µs}"`.

A **name** is `(key, latex)` or a mapping with `"key"`, `"label"` and
optionally:

| Key | Meaning |
|-----|---------|
| `"unit_choices"` | The units of this quantity; without it the widget's `unit_choices` |
| `"unit"` | A fixed unit for this quantity; without it the widget's `unit` |
| `"to_base"`, `"from_base"` | Functions converting a value of this quantity (in its own base unit) to the base quantity and back; they must be monotonic over the allowed range |
| `"reciprocal"` | A number `k`, short for the pair `k / value` (ν = c/λ: `c`; A = 1/τ: `1`), which can be written in JSON |

Without a conversion the choice is just another name for the same number.
When another name is chosen, the unit becomes the one last used for that
name (its first unit before any was picked); names that share the widget's
`unit_choices` share the chosen unit.

**Limits** (`min_limit`, `max_limit`) are those of the base value, whatever
is shown. A number is allowed when its base value is: with `min_limit=0`
excluded and `max_limit=0.3` (m), the field accepts 0 < x ≤ 300 in mm, and
ν ≥ c/0.3 in Hz (a decreasing conversion turns the limits around; ν = 0 has
no wavelength and is refused). A number within rounding of a limit counts as
the limit. `set_value` and `set_base_value` outside the limits raise
`ValueError`. A value with no finite image (λ = 0 shown as ν) reads `inf` or
`nan`; such a field can be left as it is.

| Method or signal | Meaning |
|------------------|---------|
| `get_value()`, `set_value(x)` | The number in the chosen unit, for the chosen name |
| `get_base_value()`, `set_base_value(x)` | The same value as the base quantity in the base unit (without choices: the value) |
| `get_unit()`, `set_unit(key)` | The chosen unit (`None` when the unit is not a choice) |
| `get_label_choice()`, `set_label_choice(key)` | The chosen name (`None` when the name is not a choice) |
| `unit_keys()`, `label_choice_keys()` | The keys to choose from |
| `set_unit_choices(units, current=None, label_choice=None)` | Replace the units (of the widget, or of one name); the chosen key is kept if still there |
| `unitChanged(key)`, `labelChoiceChanged(key)` | The user picked another unit or name |

The setters are silent, as all setters. `set_unit` and `set_label_choice`
convert the number as a pick by the user does, so to set a number with its
unit and name, set the name, then the unit, then the value (a
[page](panel.md#name-and-unit-choices) does this for you).

A pick by the user emits `labelChoiceChanged` (for a name), then
`unitChanged` (if the unit changed), then `valueChanged` with the converted
number: always, and last, also when the number is the same (0 stays 0). The
widget is in its new state before the first signal, so `get_value()`,
`get_unit()` and `get_label_choice()` agree inside every handler; an app
that reacts once per change listens to `valueChanged`.

Integer line edits (`value_is_int`) take no choices. `set_label` changes a
fixed name only. Tab goes from the name to the field to the unit. In a
panel, a name combo box takes part in the name column: the "=" stays right
after it and the fields of all rows line up.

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
| `a` (pulse) / `y` (step), `x0`, `w`, `wl`, `wr` | `MultiVariableSlider` properties: `label`, `html_label` (Show values table), `unit`, `min_val`, `max_val`, `init_vals`, `val_fmt` (default `"{:.3S}"`), `min_limit`, `max_limit`, `min_limit_inclusive`, `max_limit_inclusive`, `show_range`, `plain_from` |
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
