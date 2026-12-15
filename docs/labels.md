# Labels

`MathLabel` displays a math expression rendered by Matplotlib. It behaves like
a `QLabel` and is used for slider names, units and formulas throughout
sciwidgets. Import it from `sciwidgets.labels`.

```python
from sciwidgets.labels import MathLabel

label = MathLabel(r"\Omega_{\mathrm{R}} = \frac{d\,E}{\hbar}", font_size=18)
```
<img src="figures/labels_demo.png" width="565" alt="MathLabel demo: LaTeX (left) and mathtext (right)">

Run `python -m sciwidgets.labels` to see examples and try your own
expressions.

## Writing the text

The text is always rendered in **math mode**: sciwidgets wraps it in `$...$`
for you, so do not add the dollar signs yourself. Plain words therefore need
`\mathrm{...}` to appear upright and with normal spacing:

```python
MathLabel(r"\mathrm{Population}\ \Delta N")   # good
MathLabel("Population")                       # renders as italic P·o·p·u…
```

Use raw strings (`r"..."`) so backslashes reach LaTeX unchanged.

For the micro sign of a unit write the character itself: `"\\mathrm{µm}"` is
upright with LaTeX and with mathtext. `\mu` is the italic Greek letter (with
LaTeX also inside `\mathrm`), right for a variable, wrong for a unit.

Write a large fraction as `\displaystyle\frac{a}{b}`: with LaTeX it is set in display style;
without LaTeX (mathtext) the label renders it as `\dfrac{a}{b}`, and drops any other
`\displaystyle`, so one text works in both.

A disabled label is greyed like Qt's own labels, also when it is disabled
through a parent (a disabled group greys the names and units of its fields):
without `text_color` it takes the palette's disabled text color; with one, that
color fades (its alpha drops to the disabled color's, or 0.45 where the style
greys by color).

## Arguments

| Argument | Default | Meaning |
|----------|---------|---------|
| `text` | `""` | The expression, without `$` |
| `font_size` | `18.0` | Font size in points |
| `text_color` | `None` | Color name, hex string or `QColor`; `None` follows the palette's text color (light and dark mode) |
| `alignment` | `Qt.AlignCenter` | Position of the rendered text inside the label |
| `fix_size` | `False` | Fix the label to the text's natural size instead of only using it as the minimum |
| `keep_aspect_ratio` | `True` | Scale uniformly; `False` stretches the text to fill the label |
| `use_tex` | `True` | Allow external LaTeX for this label (see below) |
| `pad_inches` | `0.06` | Padding around the text |
| `parent` | `None` | Parent widget |

Change the text later with `set_text(text, font_size=None, pad_inches=None)`.

The label scales its picture to fill the space it gets, so in a tall layout
cell the text grows beyond `font_size`. Use `fix_size=True` when it must stay
at its natural size.

When the label is disabled, the text is drawn with the palette's disabled
transparency, like other Qt widgets.

## MathComboBox

A combo box whose items are math text, for choices such as units or symbols.
Qt draws plain text only in combo boxes, so each item is rendered like a
`MathLabel` (to SVG) and painted as a vector when the box paints, in the closed
box and in its list:

```python
from sciwidgets.labels import MathComboBox

units = MathComboBox([(r"\mathrm{m}", "m"), ("\\mathrm{µm}", "um"), (r"\mathrm{s}^{-1}", "1/s")])
units.set_current_key("um")
units.currentKeyChanged.connect(lambda key: print(key))     # the user picked another item
```

An item is LaTeX text (no `$`) or a `(text, key)` pair; the key is the item's
user data and defaults to the text. `current_key()` and `set_current_key(key)`
read and set the selection, `set_items(items, current=None)` replaces the
items (the current key is kept if it is still there), `items()` and `keys()`
list them. The setters are silent; `currentKeyChanged` is for the user's
picks. Arguments: `items`, `font_size` (18, as the names of the parameter
widgets, so "[λ ▾] =" looks like "λ ="), `use_tex`, `parent`.

The box is as narrow as its widest item allows and as tall as an ordinary
combo box (taller only for an item that would not fit, such as a fraction);
items share a baseline. The items have empty text and no icon: the box lets
the style draw its frame and arrow, then paints the current item's SVG in the
style's edit field; the list has an item delegate that lets the style draw the
row and its selection, then paints the item. As no picture is made, the items
are exactly as sharp as a `MathLabel` on any screen and zoom (HiDPI and Retina
included). They take the palette's text color when painted, so they follow
light and dark mode; they grey when the box (or a row) is disabled, and the
highlighted row of the list takes the highlighted-text color. Renderings are
cached: the same text, color and size is rendered once, also across boxes.
The LaTeX text of each item is its accessible text. `ParameterLineEdit` uses
it for [names and units to choose from](params.md#choosing-the-unit-and-the-name).

## LaTeX or mathtext

Rendering uses one of two engines:

- **External LaTeX**, when a LaTeX installation is found on the system: the
  best typography, but each render starts a LaTeX process, which takes a
  moment.
- **Matplotlib mathtext** otherwise: no installation needed, fast, and it
  covers most everyday notation.

A label uses LaTeX only when both its own `use_tex` is `True` and LaTeX is
enabled globally. The global switch defaults to "LaTeX found on `PATH`"; you
can override it at startup, before creating any labels:

```python
from sciwidgets.labels import set_latex_enabled

set_latex_enabled(False)   # always use mathtext
```

This is also the fix when LaTeX is installed but incomplete (Matplotlib
needs, for example, the `cm-super` and `type1cm` packages): rendering then
fails with a `RuntimeError` mentioning `latex`, and switching to mathtext
avoids it.

Invalid expressions raise an exception from the constructor or `set_text`,
so catch it if the text comes from the user.

## Right-click menu

A label can carry its own small context menu:

```python
label.set_menu_items([
    {"id": "copy", "text": "Copy Formula"},
    {"id": "sep"},
    {"id": "show_units", "text": "Show Units", "checkable": True, "checked": True},
])
label.rightClickRequested.connect(lambda item_id, checked: print(item_id, checked))
```

Each item is a dict with `id` and `text`, and optionally `enabled`,
`checkable` and `checked`; `{"id": "sep"}` is a separator. Update items later
with `set_menu_item_checked(id, checked)` and `set_menu_item_enabled(id,
enabled)`, or switch the menu off with `set_editable(False)`.

A right-click on a label is also passed on to its parent widget. That is how
right-clicking a slider's name opens the slider's menu.
