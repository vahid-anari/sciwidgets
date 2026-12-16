# Parameter panels

Build a whole panel of parameter widgets — groups, columns, tabs — from a
plain description, for example a section of a JSON settings file, and read or
restore all of its values as one dict. Import from `sciwidgets.panel`.

<img src="figures/panel_demo.png" width="932" alt="Panel demo">

Run `python -m sciwidgets.panel` to try it.

## A single widget

A widget is described by its `"type"` and its constructor arguments, under the
same names as in Python:

```python
from sciwidgets.panel import widget_from_spec

slider = widget_from_spec({
    "type": "float-slider", "label": "t_0", "unit": "\\mathrm{s}",
    "min_val": 0, "max_val": 10, "init_val": 2.5, "val_fmt": "{:.2f}",
})
```

| Type | Widget |
|------|--------|
| `float-slider`, `int-slider` | `FloatSlider`, `IntSlider` |
| `array-slider` | `ArraySlider` |
| `float-range-slider` (or `range-slider`), `int-range-slider` | `FloatRangeSlider`, `IntRangeSlider` |
| `multi-slider` | `MultiVariableSlider` |
| `line-edit`, `combo-box`, `toggle` | `ParameterLineEdit`, `ParameterComboBox`, `ParameterToggle` |
| `pulse`, `step` | `PulseProfileWidget`, `StepProfileWidget` (see [profile editors](params.md#profile-editors)) |

Two values have a JSON form: `"orientation": "h"` or `"v"`, and `"features"`
as a name or a list of names (`["defaults", "config"]`, see
[sliders](sliders.md#menu-features)).

A misspelled key fails with the constructor's own message, which usually
suggests the right name:

```
TypeError: float-slider at 'grid.t_max': FloatSlider.__init__() got an unexpected keyword argument 'maxval'. Did you mean 'max_val'?
```

## A page

`ParameterPage` lays widgets out from a nested description. Every widget needs
a `"path"`, its id within the panel:

```python
from sciwidgets.panel import ParameterPage

page = ParameterPage({"column": [
    {"group": "Time grid", "column": [
        {"type": "float-slider", "path": "grid.t_max", "label": "t_\\mathrm{max}",
         "min_val": 1, "max_val": 1000, "init_val": 200},
        {"type": "int-slider", "path": "grid.nt", "label": "N_t",
         "min_val": 100, "max_val": 100000, "init_val": 4000}]},
    {"row": [
        {"type": "toggle", "path": "normalize", "text": "Normalize"},
        {"stretch": 1}]}
]})
```

| Item | Meaning |
|------|---------|
| `{"column": [...]}` | items stacked vertically; the name and value columns of the widgets directly in it line up |
| `{"row": [...]}` | items side by side |
| `{"group": "Title", "column": [...]}` | a titled box (also with `"row"`) |
| `{"stretch": n}` | on its own: empty space; on any other item: that item's share of free space |

Content starts at the top. A page does not scroll: its minimum size is what
its widgets need, so all parameters are always visible.

### Lining up several groups

By default each column (each group) lines up on its own, so sliders in two
groups of one page may start at different places. `align="page"` gives all
widgets of the page's columns one name width and one value width instead:

```python
page = ParameterPage(layout, align="page")
```

Widgets line up when they sit at the same depth, e.g. each in a group. A
widget outside any group starts a group margin further left; put it in a
group too if it should line up with the others. A pulse or step editor
aligns its own sliders and is not part of the page alignment.

## Tabs

`ParameterTabs` puts several pages in tabs. Paths are unique across all tabs:

```python
from sciwidgets.panel import ParameterTabs

tabs = ParameterTabs({"tabs": [
    {"id": "grid", "title": "Grid", "layout": {"column": [...]}},
    {"id": "sample", "title": "Sample", "layout": {"column": [...]}},
]})
tabs.set_tab_enabled("sample", False)
```

Other tab methods: `tab_ids()`, `page(id)`, `set_tab_visible`,
`set_current_tab`, `current_tab()`. A tab hidden with
`set_tab_visible(id, False)` no longer counts in the panel's size, so a tall
hidden tab leaves no empty space under the others.

`"align"` (see above) can be set on a tab, `{"id": "grid", "align": "page",
...}`, or next to `"tabs"` as the default of every tab:

```python
tabs = ParameterTabs({"align": "page", "tabs": [...]})
```

## Values, configuration and signals

Pages and tabs read and write everything as flat dicts keyed by path:

```python
values = tabs.get_value()      # {"grid.t_max": 200.0, "grid.nt": 4000, ...}
config = tabs.get_config()     # {"grid.t_max": {"min_val": 1.0, "max_val": 1000.0, ...}, ...}

tabs.set_config(config)        # restore the configuration first,
tabs.set_value(values)         # then the values

tabs.valueChanged.connect(lambda path, value: ...)
tabs.configChanged.connect(lambda path, config: ...)
```

The same rules as for the widgets hold: the signals are for user actions only,
the setters are silent, and setters ignore paths they don't know, so a file
saved by an older version still loads.

Single widgets: `paths()`, `get_widget(path)`, `items()`,
`set_widget_visible(path, bool)`, `set_widget_enabled(path, bool)`,
`get_base_value(path)`.

## Name and unit choices

A `line-edit` takes `"unit_choices"` and `"label_choices"` as in Python (see
[ParameterLineEdit](params.md#choosing-the-unit-and-the-name)); in JSON a unit
is `["\\mathrm{mm}", 1e-3, "mm"]` and a conversion is `"reciprocal": k`
(functions cannot be written in JSON). Its value is the number as entered, in
the chosen unit and for the chosen name, so give the two choices paths of
their own and they are stored with the number:

```json
{"type": "line-edit", "path": "line.value",
 "label_path": "line.quantity", "unit_path": "line.unit",
 "init_val": 44.9, "init_unit": "mm", "min_limit": 0, "min_limit_inclusive": false,
 "label_choices": [
   {"key": "wavelength", "label": "\\lambda",
    "unit_choices": [["\\mathrm{m}", 1, "m"], ["\\mathrm{mm}", 1e-3, "mm"]]},
   {"key": "frequency", "label": "\\nu", "reciprocal": 299792458.0,
    "unit_choices": [["\\mathrm{Hz}", 1, "Hz"], ["\\mathrm{GHz}", 1e9, "GHz"]]}]}
```

| Key | Meaning |
|-----|---------|
| `"label_path"` | Path under which the chosen name (its key, a string) is a value of the page |
| `"unit_path"` | Path under which the chosen unit (its key) is a value of the page |

```python
page.get_value()        # {"line.value": 6.7, "line.quantity": "frequency", "line.unit": "GHz", ...}
page.get_base_value("line.value")     # 0.0447... : the wavelength in m, for computing
```

The three paths behave like any other value: `get_value()` returns them and
`set_value()` restores them, so a saved file reads as the user typed it and
opens with exactly the same number. `set_value` takes them in any order:
names are set first, then units (a unit belongs to a name), then the numbers.
Given only a unit or a name, it converts the number, as a pick by the user
does. A unit path is `None` while the chosen name has a fixed unit. Without
the two keys a number alone does not say what it means: leave them out only
where the choice is fixed by the app.

`get_base_value(path)` (pages and tabs) gives the value as the base quantity
in the base unit, converted when asked; for any other widget it is the value.
The limits of the description are those of the base value.

When the user picks another name or unit, `valueChanged` reports the name
path (for a name), then the unit path (if the unit changed), then the
widget's path with the converted number, always and last. The page is in its
new state before the first of them, so `get_value()` is coherent inside every
handler; an app that follows single notifications has number, unit and name
together once the widget's own path arrives.

`get_widget(path)` of a choice path returns the line edit it belongs to.

In a column, a name combo box takes part in the name alignment: its "=" stays
right after it and the fields of all rows keep one left edge. A unit combo box
starts right after the field, where a fixed unit label starts.

## Shorter descriptions

**Templates** describe a widget once; each use adds or overrides keys. Nested
dicts merge key by key:

```json
{
  "templates": {
    "window": {"type": "range-slider", "min_val": 0, "max_val": 100,
               "init_vals": [10, 60], "val_fmt": "{:.1f}"}
  },
  "tabs": [{"id": "display", "title": "Display", "layout": {"column": [
    {"template": "window", "path": "display.t", "label": "t"},
    {"template": "window", "path": "display.f", "label": "F", "max_val": 200}
  ]}}]
}
```

A template can itself use `"template"` to build on another one.

**Defaults** on a container apply to every widget inside it, nested containers
included; next to `"tabs"`, they apply to the whole panel. A key reaches only
the widgets that accept it, so `{"val_fmt": "{:.3S}"}` sets the sliders and
skips the toggles:

```json
{"group": "Range", "defaults": {"val_fmt": "{:.3S}", "use_margins": true}, "column": [...]}
```

The most specific value wins: template, then outer defaults, then inner
defaults, then the widget's own keys. A defaults key that no widget accepts is
reported as an error, which catches typos.

## Your own widget types

Any `ParameterWidgetBase` subclass can be used in descriptions once
registered. The description's keys are passed to its constructor:

```python
from sciwidgets.panel import register_type

register_type("gauss", GaussWidget)
```

```json
{"type": "gauss", "path": "pump.gauss1", "amplitude": 1.0, "width": 10.0}
```

A constructor with `**kwargs` receives every key, including any defaults.
